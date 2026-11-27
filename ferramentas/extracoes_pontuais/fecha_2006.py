"""Fecha o CACD_2006. Tres defeitos:

1. 77 linhas do CADERNO DELTA ficaram em fase 2 — mas o PDF e a "SEGUNDA ETAPA"
   do TPS (1a fase; o gabarito oficial cobre questoes 1-65 continuas). Promove
   para fase 1 (stage primeira_fase), preservando question_id.
2. 1 linha-blob: a prova ALFA inteira (42k chars) como um essay de fase 2.
   Remove — duplicata do conteudo ja transcrito na fase 1.
3. 10 linhas de rules com texto = so cabecalho de pagina ("Terceira Fase Prova
   Escrita de Noções de Direito/Economia"). Os PDFs tem as questoes reais na
   camada de texto: extrai e substitui por linhas de fase 3.

Nao roda import_manual completo (correcoes posteriores aos JSONLs no parquet).

Uso: python ferramentas/extracoes_pontuais/fecha_2006.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parser.document_loader import source_type_for  # noqa: E402
from parser.models import question_id  # noqa: E402

PARQUET = ROOT / "data" / "processed" / "questions.parquet"
FOOTER = re.compile(r"www\.pciconcursos\.com\.br|www\.cespe\.unb\.br")
RE_Q = re.compile(r"Questão\s+(\d{1,2})")  # case-sensitive: rascunho usa "QUESTÃO"


def pdf_text(p: Path) -> str:
    doc = pymupdf.open(p)
    t = " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
    return FOOTER.sub(" ", t).strip()


def extract_questions(pdf: Path, expect: int) -> list[dict]:
    t = pdf_text(pdf)
    marks = [(m.group(1), m.start(), m.end()) for m in RE_Q.finditer(t)]
    assert len(marks) == expect, (
        f"{pdf.name}: esperava {expect} questoes, achei {len(marks)}"
    )
    out = []
    for i, (qn, s, e) in enumerate(marks):
        body = t[e : (marks[i + 1][1] if i + 1 < len(marks) else len(t))].strip(" –-")
        out.append({"qn": int(qn), "text": f"QUESTÃO {qn} {body}"})
    return out


def main() -> None:
    cur = ROOT / "data" / "raw" / "CACD_2006" / "cursocacd"
    df = pd.read_parquet(PARQUET)
    d6 = df[df.contest_id == "CACD_2006"]
    p2 = d6[d6.phase == 2]

    delta = p2[p2.source_file.str.contains("objetiva_2")]
    assert len(delta) == 77, f"esperava 77 linhas DELTA, achei {len(delta)}"
    assert set(delta.answer.notna()) == {False}, "DELTA ja tem resposta?"
    df.loc[delta.index, "phase"] = 1
    df.loc[delta.index, "stage"] = "primeira_fase"
    print(f"promovidas fase 2 -> 1: {len(delta)}")

    blob = p2[p2.source_file.str.contains("TPS_MANHA")]
    assert len(blob) == 1
    df = df[~df.index.isin(blob.index)]
    print("blob ALFA removido")

    novas = []
    for pdf, disc in (
        ("discursiva_direito__bf5ed6ce.pdf", "Direito"),
        ("discursiva_economia__7f820e58.pdf", "Economia"),
    ):
        qs = extract_questions(cur / pdf, 5)
        for q in qs:
            src = f"data/raw/CACD_2006/cursocacd/{pdf}"
            novas.append(
                {
                    "question_id": question_id(
                        "CACD_2006", "terceira_fase", disc, q["qn"], None
                    ),
                    "parent_question_id": None,
                    "contest_id": "CACD_2006",
                    "year": 2006,
                    "phase": 3,
                    "stage": "terceira_fase",
                    "discipline": disc,
                    "discipline_canon": None,
                    "question_number": q["qn"],
                    "item_number": None,
                    "question_type": "essay",
                    "question_text": q["text"],
                    "item_text": None,
                    "alternatives": None,
                    "answer": None,
                    "source_type": source_type_for(Path(src), {}),
                    "source_file": src,
                    "extraction_method": "manual",
                    "warnings": None,
                    "notes": "reextraido do PDF (rules tinham so o cabecalho de pagina)",
                    "topic": None,
                }
            )
    stubs = p2[p2.source_file.str.contains("discursiva")]
    assert len(stubs) == 10
    assert not (set(n["question_id"] for n in novas) & set(df.question_id)), (
        "colisao de id"
    )
    df = df[~df.index.isin(stubs.index)]
    print(f"stubs de cabecalho (fase 2) trocados por {len(novas)} questoes de fase 3")

    df = pd.concat([df, pd.DataFrame(novas)], ignore_index=True)
    df.to_parquet(PARQUET, index=False)

    chk = df[df.contest_id == "CACD_2006"]
    print("2006 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))


if __name__ == "__main__":
    main()
