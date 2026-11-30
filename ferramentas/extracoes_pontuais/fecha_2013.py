"""Fecha o CACD_2013 (a 1a fase ja esta fechada: 128 itens, qn 1-65
continuo, 121 respondidas + 7 anuladas oficiais documentadas; o defeito
antigo das linhas qn 174-227 ja foi corrigido nas sessoes do M1).

Correcoes nas fases avancadas (16 linhas wayback de fase 3):
1. Remove as 16 linhas wayback (4 provas: PI, Economia, HB — esta com
   question_type certo_errado errado — e Geografia) — substituidas pela
   extracao cursocacd (cursocacd vence wayback; precedentes: promovidas
   2008-2012).
2. Extrai das provas escritas cursocacd: QUESTAO 1-4 de Direito, HB,
   Geografia, PI e Economia -> fase 3; Ingles = TRANSLATION + SUMMARY +
   COMPOSITION (qn 1-3) -> fase 3.
3. Portugues: PARTE I redacao + PARTE II exercicios 1 e 2 -> fase 2.
4. Espanhol/Frances (4a fase classificatoria): prova inteira em 1 linha
   cada, mantidos com nota.

Uso: python ferramentas/extracoes_pontuais/fecha_2013.py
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
CUR = ROOT / "data" / "raw" / "CACD_2013" / "cursocacd"

PDFS = {
    "discursiva_direito__dbce4ee5.pdf": "Direito",
    "discursiva_historia__f0a3fd79.pdf": "História do Brasil",
    "discursiva_geografia__92c19ed3.pdf": "Geografia",
    "discursiva_pol_internacional__57311c58.pdf": "Política Internacional",
    "discursiva_economia__32673f06.pdf": "Economia",
}


def pdf_text(p: Path) -> str:
    doc = pymupdf.open(p)
    t = " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
    return FOOTER.sub(" ", t).strip()


def corta(body: str) -> str:
    body = re.split(r"\s+RASCUNHO|\s+[–—-]\s*DRAFT", body)[0]
    body = re.sub(r"QUEST[ÃA]O\s+\d{1,2}\s*$", "", body)
    return body.strip(" –-")


def linha(contest, stage, disc, qn, text, src, note, phase):
    return {
        "question_id": question_id(contest, stage, disc, qn, None),
        "parent_question_id": None,
        "contest_id": contest,
        "year": 2013,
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
    novas = []

    for name, disc in PDFS.items():
        t = pdf_text(CUR / name)
        marks = [
            (int(m.group(1)), m.start(), m.end())
            for m in re.finditer(r"QUEST[ÃA]O\s+(\d{1,2})", t)
            if "RASCUNHO" not in t[m.end() : m.end() + 25]
        ]
        assert [q for q, _, _ in marks] == [1, 2, 3, 4], f"{name}: {marks}"
        src = f"data/raw/CACD_2013/cursocacd/{name}"
        for i, (qn, _, e) in enumerate(marks):
            fim = marks[i + 1][1] if i + 1 < len(marks) else len(t)
            body = corta(t[e:fim])
            novas.append(
                linha(
                    "CACD_2013",
                    "terceira_fase",
                    disc,
                    qn,
                    f"QUESTÃO {qn} {body}",
                    src,
                    "extraido da camada de texto do PDF cursocacd (substitui wayback)",
                    3,
                )
            )
        print(f"{disc}: 4 questoes extraidas")

    ti = pdf_text(CUR / "discursiva_ingles__2a3dad2b.pdf")
    secs = [
        (m.group(0), m.start())
        for m in re.finditer(r"TRANSLATION|SUMMARY|COMPOSITION", ti)
        if "RASCUNHO" not in ti[m.start() : m.start() + 25]
        and "DRAFT" not in ti[m.start() : m.start() + 30]
    ]
    assert [s for s, _ in secs] == [
        "TRANSLATION",
        "TRANSLATION",
        "SUMMARY",
        "COMPOSITION",
    ], secs
    src = "data/raw/CACD_2013/cursocacd/discursiva_ingles__2a3dad2b.pdf"
    for i, (sec, e) in enumerate(secs, 1):
        fim = secs[i][1] if i < len(secs) else len(ti)
        body = corta(ti[e:fim])
        novas.append(
            linha(
                "CACD_2013",
                "terceira_fase",
                "Língua Inglesa",
                i,
                body,
                src,
                "extraido da camada de texto do PDF cursocacd",
                3,
            )
        )
    print("Língua Inglesa: TRANSLATION A/B + SUMMARY + COMPOSITION extraidas")

    tp = pdf_text(CUR / "discursiva_portugues__11e4da1a.pdf")
    parts = [
        (m.start(), m.group(0))
        for m in re.finditer(r"PARTE [IVX]+ – [A-ZÁÉÃÔ]+( \d)?", tp)
    ]
    reais_p = [p for p in parts if "RASCUNHO" not in tp[p[0] : p[0] + 60]][:3]
    assert len(reais_p) == 3, reais_p
    src = "data/raw/CACD_2013/cursocacd/discursiva_portugues__11e4da1a.pdf"
    for i, (st, tit) in enumerate(reais_p, 1):
        fim = reais_p[i][0] if i < len(reais_p) else len(tp)
        body = corta(tp[st + len(tit) : fim])
        novas.append(
            linha(
                "CACD_2013",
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

    te = pdf_text(CUR / "discursiva_espanhol_frances__7950e2cb.pdf")
    ie = te.find("PROVA ESCRITA DE LÍNGUA ESPANHOLA")
    ifr = te.find("PROVA ESCRITA DE LÍNGUA FRANCESA")
    assert 0 <= ie < ifr
    assert "RASCUNHO" not in te[ifr : ifr + 40] and "DRAFT" not in te[ifr : ifr + 40]
    src = "data/raw/CACD_2013/cursocacd/discursiva_espanhol_frances__7950e2cb.pdf"
    for qn, (ini,) in enumerate([(ie,), (ifr,)], 1):
        fim = ifr if qn == 1 else len(te)
        body = corta(te[ini:fim])
        novas.append(
            linha(
                "CACD_2013",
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

    wayback = df[
        (df.contest_id == "CACD_2013")
        & (df.phase == 3)
        & df.source_file.str.contains("wayback")
    ]
    assert len(wayback) == 16, f"esperava 16 wayback, achei {len(wayback)}"
    df = df[~df.index.isin(wayback.index)]
    print("linhas wayback substituidas:", len(wayback))

    ids = set(n["question_id"] for n in novas)
    assert len(ids) == len(novas), "id duplicado nas novas"
    assert not (ids & set(df.question_id)), "colisao de id"
    df = pd.concat([df, pd.DataFrame(novas)], ignore_index=True)
    df.to_parquet(PARQUET, index=False)
    chk = df[df.contest_id == "CACD_2013"]
    print("2013 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))


if __name__ == "__main__":
    main()
