"""Marca os 3 itens anulados do TPS 2007 (gabarito oficial, pag. final).

O gabarito definitivo anula q46/item 1, q57/item 2 e q64/item 3 ("+").
Nao viraram chaves no cache, entao ficaram sem resposta e sem motivo —
a regra M1.5 exige notes de anulado em todo item sem resposta.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARQUET = ROOT / "data" / "processed" / "questions.parquet"

ANULADOS = [("CACD_2007", 46, 1), ("CACD_2007", 57, 2), ("CACD_2007", 64, 3)]


def main() -> None:
    df = pd.read_parquet(PARQUET)
    m = pd.Series(False, index=df.index)
    for contest, qn, itn in ANULADOS:
        m |= (
            (df.contest_id == contest)
            & (df.question_number == qn)
            & (df.item_number == itn)
            & df.answer.isna()
        )
    assert m.sum() == 3, f"esperava 3 anulados, achei {m.sum()}"
    df.loc[m, "notes"] = "anulado no gabarito definitivo do TPS 2007 (oficial)"
    df.to_parquet(PARQUET, index=False)
    print("itens anulados marcados:", int(m.sum()))


if __name__ == "__main__":
    main()
