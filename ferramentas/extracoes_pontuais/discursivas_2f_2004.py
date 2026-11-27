"""Reconstroi as linhas de 2a fase (provas escritas) de CACD_2004.

As 3 linhas atuais sao stubs de extracao automatica (só o cabecalho da pagina).
Os PDFs archive/prova_disc_ing.pdf e archive/prova_disc_port.pdf tem camada de
texto; este script extrai o enunciado de cada parte, emite JSONL e faz o merge
cirurgico no parquet (remove os stubs, adiciona as novas linhas). Nao roda o
import_manual completo — o parquet commitado tem correcoes posteriores aos
JSONLs (canon/topic do M2) que o reimport regressaria.

Uso: python ferramentas/extracoes_pontuais/discursivas_2f_2004.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parser.document_loader import source_type_for  # noqa: E402
from parser.models import Question, question_id  # noqa: E402
from parser.parsers.base import normalize_disc  # noqa: E402

PARQUET = ROOT / "data" / "processed" / "questions.parquet"
OUT_JSONL = ROOT / "data" / "raw" / "CACD_2004" / "archive" / "discursivas_2004.jsonl"
FOOTER = "www.pciconcursos.com.br"


def page_text(pdf: Path) -> str:
    doc = pymupdf.open(pdf)
    t = " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
    return t.replace(FOOTER, " ").strip()


def cut(t: str, start: str | None, end: str) -> str:
    i = t.find(start) if start else 0
    j = t.find(end, i)
    assert i >= 0 and j > i, f"marcador nao achado: {start!r} / {end!r}"
    return t[i:j].strip()


def make(contest: str, disc: str, qn: int, text: str, source: str) -> Question:
    stage = "segunda_fase"
    d = normalize_disc(disc)
    return Question(
        question_id=question_id(contest, stage, d, qn, None),
        contest_id=contest,
        year=2004,
        phase=2,
        stage=stage,
        discipline=d,
        question_number=qn,
        item_number=None,
        item_text=None,
        question_type="essay",
        question_text=text,
        alternatives=[],
        answer=None,
        source_type=source_type_for(Path(source), {}),
        source_file=source,
        extraction_method="manual",
        warnings=[],
    )


def main() -> None:
    raw = ROOT / "data" / "raw" / "CACD_2004" / "archive"

    ing = page_text(raw / "prova_disc_ing.pdf")
    marks = [
        "PART 1 – Translation A",
        "PART 1 – Translation B",
        "PART 2 – SUMMARY",
        "PART 3 – COMPOSITION",
    ]
    pos = [ing.find(m) for m in marks] + [len(ing)]
    assert all(p >= 0 for p in pos[:4]), "marcador de parte do Ingles nao achado"
    ing_parts = [
        f"{marks[i]} {ing[pos[i] + len(marks[i]) : pos[i + 1]].strip()}"
        for i in range(4)
    ]

    port = page_text(raw / "prova_disc_port.pdf")
    p1 = cut(
        port, "Valendo-se da leitura dos textos I, II e III", "(valor: setenta pontos)"
    )
    p2 = cut(port, "PARTE II – RESUMO", "(valor: trinta pontos)")
    port_parts = [p1, p2]

    note = "transcricao da prova escrita (camada de texto do PDF)"
    qs = [
        make(
            "CACD_2004",
            "Língua Inglesa",
            i + 1,
            t,
            "data/raw/CACD_2004/archive/prova_disc_ing.pdf",
        )
        for i, t in enumerate(ing_parts)
    ]
    qs += [
        make(
            "CACD_2004",
            "Língua Portuguesa",
            i + 1,
            t,
            "data/raw/CACD_2004/archive/prova_disc_port.pdf",
        )
        for i, t in enumerate(port_parts)
    ]

    OUT_JSONL.write_text(
        "\n".join(json.dumps(q.model_dump(), ensure_ascii=False) for q in qs) + "\n",
        encoding="utf-8",
    )
    print(f"jsonl: {OUT_JSONL.name} ({len(qs)} linhas)")

    df = pd.read_parquet(PARQUET)
    stub_sources = {
        "data/raw/CACD_2004/archive/prova_disc_ing.pdf",
        "data/raw/CACD_2004/archive/prova_disc_port.pdf",
        "data/raw/CACD_2004/archive/prova_obj.pdf",
    }
    stubs = df[
        (df.contest_id == "CACD_2004")
        & (df.phase == 2)
        & (df.source_file.isin(stub_sources))
    ]
    print(f"stubs a remover: {len(stubs)}")
    assert len(stubs) == 3
    new_ids = {q.question_id for q in qs}
    df = df[~df.question_id.isin(set(stubs.question_id) | new_ids)]
    recs = [
        {
            "question_id": q.question_id,
            "parent_question_id": None,
            "contest_id": q.contest_id,
            "year": q.year,
            "phase": q.phase,
            "stage": q.stage,
            "discipline": q.discipline,
            "question_number": q.question_number,
            "item_number": None,
            "question_type": q.question_type,
            "question_text": q.question_text,
            "item_text": None,
            "alternatives": None,
            "answer": None,
            "source_type": q.source_type,
            "source_file": q.source_file,
            "extraction_method": "manual",
            "warnings": None,
            "notes": note,
            "discipline_canon": None,
            "topic": None,
        }
        for q in qs
    ]
    df = pd.concat([df, pd.DataFrame(recs)], ignore_index=True)
    df.to_parquet(PARQUET, index=False)
    print(f"parquet: {len(df) - len(recs)} -> {len(df)}")
    chk = df[(df.contest_id == "CACD_2004") & (df.phase == 2)]
    print("2a fase 2004 agora:")
    print(
        chk[["question_number", "discipline", "question_type"]]
        .assign(qt_len=chk.question_text.str.len())
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
