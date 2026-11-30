"""Fecha o CACD_2012 (a 1a fase ja esta fechada: 164 itens, qn 1-65
continuo, 163 respondidas + 1 anulada oficial q24, texto e canon 100%).

Correcoes nas fases avancadas (65 linhas de fase 2 + 4 de Direito):
1. Remove 65 blobs IRBr11_Tipo1 (TPS q1-65 gravados inteiros) —
   duplicatas/complementos das linhas item-level ja fechadas na fase 1
   (precedente: IRBr11 2011, CAD_VERDE 2009).
2. Promove para fase 3 as 4 linhas de Direito (conteudo real, sem disciplina).
3. Extrai das provas escritas cursocacd (edital: 3a fase = HB, Geografia,
   PI, Ingles, Economia, Direito): QUESTAO 1-4 de Historia, Geografia, PI
   e Economia; Ingles = TRANSLATION + SUMMARY + COMPOSITION (qn 1-3).
4. Portugues (2a fase): PARTE I redacao + PARTE II exercicios 1 e 2.
5. Espanhol/Frances (4a fase classificatoria): prova inteira em 1 linha
   cada, mantidos com nota.

Uso: python ferramentas/extracoes_pontuais/fecha_2012.py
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
CUR = ROOT / "data" / "raw" / "CACD_2012" / "cursocacd"

PDFS = {
    "discursiva_historia__da32841c.pdf": "História do Brasil",
    "discursiva_geografia__6f77f2d0.pdf": "Geografia",
    "discursiva_pol_internacional__d78d077b.pdf": "Política Internacional",
    "discursiva_economia__758c1a71.pdf": "Economia",
}


def pdf_text(p: Path) -> str:
    doc = pymupdf.open(p)
    t = " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
    return FOOTER.sub(" ", t).strip()


def corta(body: str) -> str:
    body = body.split(" RASCUNHO")[0]
    body = re.sub(r"QUEST[ÃA]O\s+\d{1,2}\s*$", "", body)
    return body.strip(" –-")


def linha(contest, stage, disc, qn, text, src, note, phase):
    return {
        "question_id": question_id(contest, stage, disc, qn, None),
        "parent_question_id": None,
        "contest_id": contest,
        "year": 2012,
        "phase": phase,
        "stage": stage,
        "discipline": disc,
        "discipline_canon": None,
        "question_number": qn,
        "item_number": None,
        "question_type": "essay",
        "question_text": text,
        "item_text": None,
        "alternatives": None,
        "answer": None,
        "source_type": source_type_for(Path(src), {}),
        "source_file": src,
        "extraction_method": "manual",
        "warnings": None,
        "notes": note,
        "topic": None,
    }


def main() -> None:
    df = pd.read_parquet(PARQUET)
    p2 = df[(df.contest_id == "CACD_2012") & (df.phase == 2)]
    novas = []

    for name, disc in PDFS.items():
        t = pdf_text(CUR / name)
        marks = [
            (int(m.group(1)), m.start(), m.end())
            for m in re.finditer(r"QUEST[ÃA]O\s+(\d{1,2})", t)
            if "RASCUNHO" not in t[m.end() : m.end() + 25]
        ]
        assert [q for q, _, _ in marks] == [1, 2, 3, 4], f"{name}: {marks}"
        src = f"data/raw/CACD_2012/cursocacd/{name}"
        for i, (qn, _, e) in enumerate(marks):
            fim = marks[i + 1][1] if i + 1 < len(marks) else len(t)
            body = corta(t[e:fim])
            novas.append(
                linha(
                    "CACD_2012",
                    "terceira_fase",
                    disc,
                    qn,
                    f"QUESTÃO {qn} {body}",
                    src,
                    "extraido da camada de texto do PDF cursocacd",
                    3,
                )
            )
        print(f"{disc}: 4 questoes extraidas")

    ti = pdf_text(CUR / "discursiva_ingles__b8d96e21.pdf")
    secs = [
        (m.group(0), m.start())
        for m in re.finditer(r"TRANSLATION|SUMMARY|COMPOSITION", ti)
    ]
    reais = [
        secs[i]
        for i, (s, p) in enumerate(secs)
        if "RASCUNHO" not in ti[p : secs[i + 1][1] if i + 1 < len(secs) else len(ti)]
    ][:3]
    assert [s for s, _ in reais] == ["TRANSLATION", "SUMMARY", "COMPOSITION"], reais
    src = "data/raw/CACD_2012/cursocacd/discursiva_ingles__b8d96e21.pdf"
    for i, (sec, e) in enumerate(reais, 1):
        fim = reais[i][1] if i < len(reais) else len(ti)
        body = corta(ti[e:fim])
        novas.append(
            linha(
                "CACD_2012",
                "terceira_fase",
                "Língua Inglesa",
                i,
                body,
                src,
                "extraido da camada de texto do PDF cursocacd",
                3,
            )
        )
    print("Língua Inglesa: TRANSLATION/SUMMARY/COMPOSITION extraidas")

    tp = pdf_text(CUR / "discursiva_portugues__224ac159.pdf")
    parts = [
        (m.start(), m.group(0))
        for m in re.finditer(r"PARTE [IVX]+ – [A-ZÁÉÃÔ]+( \d)?", tp)
    ]
    reais_p = [p for p in parts if "RASCUNHO" not in tp[p[0] : p[0] + 60]][:3]
    assert len(reais_p) == 3, reais_p
    src = "data/raw/CACD_2012/cursocacd/discursiva_portugues__224ac159.pdf"
    for i, (st, tit) in enumerate(reais_p, 1):
        fim = reais_p[i][0] if i < len(reais_p) else len(tp)
        body = corta(tp[st + len(tit) : fim])
        novas.append(
            linha(
                "CACD_2012",
                "segunda_fase",
                "Língua Portuguesa",
                i,
                f"{tit} {body}",
                src,
                "prova discursiva de Portugues (2a fase) extraida do PDF cursocacd",
                2,
            )
        )
    print("Língua Portuguesa: redacao + 2 exercicios extraidos")

    te = pdf_text(CUR / "discursiva_espanhol_frances__323012e2.pdf")
    ie = te.find("PROVA ESCRITA DE ESPANHOL")
    ifr = te.find("PROVA ESCRITA DE FRANCÊS")
    assert 0 <= ie < ifr
    src = "data/raw/CACD_2012/cursocacd/discursiva_espanhol_frances__323012e2.pdf"
    for qn, (ini,) in enumerate([(ie,), (ifr,)], 1):
        fim = ifr if qn == 1 else len(te)
        body = corta(te[ini:fim])
        novas.append(
            linha(
                "CACD_2012",
                "segunda_fase",
                "Espanhol E Francês",
                qn,
                body,
                src,
                "4a fase (classificatoria) — prova inteira em 1 linha",
                2,
            )
        )
    print("Espanhol/Frances (4a fase): 2 provas anotadas")

    irb = p2[p2.source_file.str.contains("IRBr11")]
    assert len(irb) == 65, f"esperava 65 blobs IRBr11, achei {len(irb)}"
    df = df[~df.index.isin(irb.index)]
    print("blobs IRBr11 (TPS q1-65 duplicados) removidos:", len(irb))

    direito = p2[p2.source_file.str.contains("cursocacd/discursiva_direito")]
    assert len(direito) == 4
    df.loc[direito.index, "phase"] = 3
    df.loc[direito.index, "discipline"] = "Direito"
    df.loc[direito.index, "notes"] = (
        "promovida de fase 2 para 3 (edital: Direito e da 3a fase)"
    )
    print("Direito promovido para fase 3")

    ids = set(n["question_id"] for n in novas)
    assert len(ids) == len(novas), "id duplicado nas novas"
    assert not (ids & set(df.question_id)), "colisao de id"
    df = pd.concat([df, pd.DataFrame(novas)], ignore_index=True)
    df.to_parquet(PARQUET, index=False)
    chk = df[df.contest_id == "CACD_2012"]
    print("2012 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))


if __name__ == "__main__":
    main()
