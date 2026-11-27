"""Fecha o CACD_2008.

Estrutura (edital no guia_estudos): 1a fase = TPS objetiva (2 etapas, 65
questoes) — ja fechada no parquet (209 itens, 206 respondidas + 3 anuladas);
2a fase = prova discursiva de Portugues; 3a fase = provas escritas de
Historia do Brasil, Geografia, Politica Internacional, Ingles, Economia e
Direito; 4a fase = Espanhol/Frances/Alemao (classificatoria).

Correcoes (fonte = PDFs cursocacd, camada de texto limpa; os PDFs do archive
sao so folhas de rascunho):
1. 22 stubs de cabecalho -> 18 questoes reais de fase 3 extraidas dos PDFs.
2. 4 linhas de Direito com conteudo real: promovidas de fase 2 para 3.
3. 2 linhas de Inges cursocacd (Part A stub + Part B): substituidas pelas 2
   questoes reais extraidas.
4. 1 blob (prova objetiva AGUA inteira como essay): remove — duplicata da
   fase 1.
5. Frances/Alemao (prova inteira em 1 linha): mantidos com nota de 4a fase.
6. 2 linhas de Portugues (PARTE I redacao + PARTE II exercicios) adicionadas
   na fase 2.
7. Typo "Línea Portuguesa" -> "Lingua Portuguesa" na disciplina bruta da P1.

Uso: python ferramentas/extracoes_pontuais/fecha_2008.py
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
CUR = ROOT / "data" / "raw" / "CACD_2008" / "cursocacd"

PDFS = {
    "discursiva_historia__b379aec5.pdf": ("História do Brasil", 4),
    "discursiva_geografia__581e2502.pdf": ("Geografia", 4),
    "discursiva_pol_internacional__b72fcd6e.pdf": ("Política Internacional", 4),
    "discursiva_ingles__921449c4.pdf": ("Língua Inglesa", 2),
    "discursiva_economia__1a82aa3e.pdf": ("Economia", 4),
}


def pdf_text(p: Path) -> str:
    doc = pymupdf.open(p)
    t = " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
    return FOOTER.sub(" ", t).strip()


def main() -> None:
    df = pd.read_parquet(PARQUET)
    d8 = df[df.contest_id == "CACD_2008"]
    p2 = d8[d8.phase == 2]

    novas = []
    for name, (disc, expect) in PDFS.items():
        t = pdf_text(CUR / name)
        marks = [
            (int(m.group(1)), m.end())
            for m in re.finditer(r"QUEST[ÃA]O\s+(\d{1,2})", t)
            if "RASCUNHO" not in t[m.end() : m.end() + 25]
        ]
        assert len(marks) == expect, f"{name}: esperava {expect}, achei {len(marks)}"
        for i, (qn, e) in enumerate(marks):
            body = t[e : (marks[i + 1][1] if i + 1 < len(marks) else len(t))].strip(
                " –-"
            )
            src = f"data/raw/CACD_2008/cursocacd/{name}"
            novas.append(
                {
                    "question_id": question_id(
                        "CACD_2008", "terceira_fase", disc, qn, None
                    ),
                    "parent_question_id": None,
                    "contest_id": "CACD_2008",
                    "year": 2008,
                    "phase": 3,
                    "stage": "terceira_fase",
                    "discipline": disc,
                    "discipline_canon": None,
                    "question_number": qn,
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
                    "notes": "extraido da camada de texto do PDF cursocacd",
                    "topic": None,
                }
            )

    # Portugues (2a fase): PARTE I redacao + PARTE II exercicios
    tp = pdf_text(CUR / "discursiva_portugues__67a65fe8.pdf")
    i1 = tp.find("PARTE I")
    i2 = tp.find("PARTE II")
    assert i1 >= 0 and i2 > i1
    partes = [
        ("PARTE I – REDAÇÃO", tp[i1:i2].strip()),
        ("PARTE II – EXERCÍCIOS", tp[i2:].strip()),
    ]
    for j, (tit, body) in enumerate(partes, 1):
        src = "data/raw/CACD_2008/cursocacd/discursiva_portugues__67a65fe8.pdf"
        novas.append(
            {
                "question_id": question_id(
                    "CACD_2008", "segunda_fase", "Língua Portuguesa", j, None
                ),
                "parent_question_id": None,
                "contest_id": "CACD_2008",
                "year": 2008,
                "phase": 2,
                "stage": "segunda_fase",
                "discipline": "Língua Portuguesa",
                "discipline_canon": None,
                "question_number": j,
                "item_number": None,
                "question_type": "essay",
                "question_text": f"{tit} {body}",
                "item_text": None,
                "alternatives": None,
                "answer": None,
                "source_type": source_type_for(Path(src), {}),
                "source_file": src,
                "extraction_method": "manual",
                "warnings": None,
                "notes": "prova discursiva de Portugues (2a fase) extraida do PDF cursocacd",
                "topic": None,
            }
        )

    stub_srcs = {
        "data/raw/CACD_2008/archive/IRBR_12_PROVA_ESCRITA_HISTORIA.pdf",
        "data/raw/CACD_2008/archive/IRBR_13_PROVA_ESCRITA_GEOGRAFIA.pdf",
        "data/raw/CACD_2008/archive/IRBr_13_PROVA_ESCRITA_POLITICA INTERNACIONAL.pdf",
        "data/raw/CACD_2008/archive/IRBr_13_PROVA_ESCRITA_INGLES.pdf",
        "data/raw/CACD_2008/archive/IRBr_21_PROVA ESCRITA_NOCOES_DE_ECONOMIA.pdf",
    }
    stubs = p2[p2.source_file.isin(stub_srcs)]
    assert len(stubs) == 22, f"esperava 22 stubs, achei {len(stubs)}"
    df = df[~df.index.isin(stubs.index)]
    print("stubs de cabecalho removidos:", len(stubs))

    direito = p2[p2.source_file.str.contains("cursocacd/discursiva_direito")]
    assert len(direito) == 4
    df.loc[direito.index, "phase"] = 3
    df.loc[direito.index, "stage"] = "terceira_fase"
    df.loc[direito.index, "notes"] = (
        "promovida de fase 2 para 3 (edital: Direito e da 3a fase)"
    )
    print("Direito promovido para fase 3")

    ing = p2[p2.source_file.str.contains("cursocacd/discursiva_ingles")]
    assert len(ing) == 2
    df = df[~df.index.isin(ing.index)]
    print("linhas antigas de Ingles (cursocacd) substituidas")

    blob = p2[p2.source_file.str.contains("IRBR_DIPLOMACIA_001_1")]
    assert len(blob) == 1
    df = df[~df.index.isin(blob.index)]
    print("blob AGUA removido")

    ling = df[df.source_file.str.contains("FRANCES|ALEMAO", regex=True)]
    df.loc[ling.index, "notes"] = "4a fase (classificatoria) — prova inteira em 1 linha"
    print("Frances/Alemao anotados:", len(ling))

    typo = df.discipline.eq("Línea Portuguesa")
    df.loc[typo, "discipline"] = "Língua Portuguesa"
    print("typo Línea corrigido:", int(typo.sum()))

    ids = set(n["question_id"] for n in novas)
    assert len(ids) == len(novas), "id duplicado nas novas"
    assert not (ids & set(df.question_id)), "colisao de id"
    df = pd.concat([df, pd.DataFrame(novas)], ignore_index=True)
    df.to_parquet(PARQUET, index=False)
    chk = df[df.contest_id == "CACD_2008"]
    print("2008 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))


if __name__ == "__main__":
    main()
