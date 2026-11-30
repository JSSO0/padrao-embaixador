"""Fecha o CACD_2024 (1a fase: 260 itens, 17 anulados documentados;
2a fase: 20 itens com padrao de resposta — nada faltando nas respostas).

Correcao: o Text II da prova de Lingua Inglesa (citado pelas questoes 36
e 37) nunca foi vinculado — o extrator linear descartou a passagem (nao
esta em nenhuma questao do dataset). Extrai a passagem do PDF fonte
(prova_objetiva__92fee4e3, bloco entre 'Text II' e 'Questao 36') e
prefixa o question_text da q36, espelhando o padrao da q34
('(adapted).\nBased on text I, judge...').

Uso: python ferramentas/extracoes_pontuais/fecha_2024.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

PARQUET = ROOT / "data" / "processed" / "questions.parquet"
PDF = ROOT / "data" / "raw" / "CACD_2024" / "cebraspe" / "prova_objetiva__92fee4e3.pdf"


def main() -> None:
    doc = pymupdf.open(PDF)
    t = " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
    i2 = t.find("Text II This book wants to show")
    icmd = t.find("Considering text II, judge whether")
    assert 0 < i2 < icmd
    passagem = t[i2:icmd]
    fim = passagem.rfind("(adapted).")
    assert fim > 0, passagem[-120:]
    passagem = passagem[: fim + len("(adapted).")]
    assert len(passagem) > 2000 and "lie of the land" in passagem
    print("passagem extraida:", len(passagem), "chars")

    df = pd.read_parquet(PARQUET)
    m = (df.contest_id == "CACD_2024") & (df.question_number == 36) & (df.phase == 1)
    assert m.sum() == 4, f"esperava 4 itens da q36, achei {m.sum()}"
    assert (
        df.loc[m, "question_text"]
        .eq(
            "Considering text II, judge whether the following statements are right (C) or wrong (E)."
        )
        .all()
    )
    df.loc[m, "question_text"] = passagem + "\n" + df.loc[m, "question_text"]
    df.to_parquet(PARQUET, index=False)

    chk = pd.read_parquet(PARQUET)
    r = chk[m].iloc[0]
    print("q36 qt agora:", str(r.question_text)[:90], "...")
    todos = set(chk[(chk.contest_id == "CACD_2024") & (chk.phase == 1)].question_text)
    faltando = [tx for tx in todos if "Text " in tx[:6]]
    print("textos-base de LI presentes:", sorted({tx.split(" ")[1] for tx in faltando}))


if __name__ == "__main__":
    main()
