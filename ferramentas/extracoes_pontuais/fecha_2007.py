"""Fecha o CACD_2007 parcialmente (correcao confiavel apenas).

Confiavel: as 14 stubs de rules ("Terceira Fase" = cabecalho de pagina) sao
trocadas pelas questoes reais extraidas da camada de texto dos 3 PDFs de
discursiva (Direito 5, Economia 5, Historia do Brasil 5) -> fase 3.

Bloqueado (divida documentada): o TPS 2007 teve 65 questoes em 2 etapas e o
parquet so tem itens ate a questao 38; as questoes 39-65 existem apenas nas
3 linhas-blob (prova inteira como um essay). Essas linhas sao mantidas como
unico carregador do texto ate a transcricao item-level ser concluida.

Uso: python ferramentas/extracoes_pontuais/fecha_2007.py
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


def main() -> None:
    cur = ROOT / "data" / "raw" / "CACD_2007" / "cursocacd"
    df = pd.read_parquet(PARQUET)
    p2 = df[(df.contest_id == "CACD_2007") & (df.phase == 2)]

    novas = []
    for pdf, disc in (
        ("discursiva_direito__5a34b250.pdf", "Direito"),
        ("discursiva_economia__826b9024.pdf", "Economia"),
        ("discursiva_historia__0f766089.pdf", "História do Brasil"),
    ):
        doc = pymupdf.open(cur / pdf)
        t = " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
        t = FOOTER.sub(" ", t).strip()
        marks = [
            (m.group(1), m.start(), m.end())
            for m in re.finditer(r"Questão\s+(\d{1,2})", t)
        ]
        assert len(marks) == 5, f"{pdf.name}: esperava 5 questoes, achei {len(marks)}"
        for i, (qn, _, e) in enumerate(marks):
            body = t[e : (marks[i + 1][1] if i + 1 < len(marks) else len(t))].strip(
                " –-"
            )
            src = f"data/raw/CACD_2007/cursocacd/{pdf}"
            novas.append(
                {
                    "question_id": question_id(
                        "CACD_2007", "terceira_fase", disc, int(qn), None
                    ),
                    "parent_question_id": None,
                    "contest_id": "CACD_2007",
                    "year": 2007,
                    "phase": 3,
                    "stage": "terceira_fase",
                    "discipline": disc,
                    "discipline_canon": None,
                    "question_number": int(qn),
                    "item_number": None,
                    "question_type": "essay",
                    "question_text": f"QUESTÃO {qn} {body}",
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
    assert len(stubs) == 14
    ids = set(n["question_id"] for n in novas)
    assert not (ids & set(df.question_id)), "colisao de id"
    df = df[~df.index.isin(stubs.index)]
    df = pd.concat([df, pd.DataFrame(novas)], ignore_index=True)
    df.to_parquet(PARQUET, index=False)
    chk = df[df.contest_id == "CACD_2007"]
    print("2007 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))
    print("divida: questoes 39-65 do TPS so existem nas 3 linhas-blob de fase 2")


if __name__ == "__main__":
    main()
