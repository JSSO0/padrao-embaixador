"""Fecha o CACD_2009 (a 1a fase ja esta fechada: 221 itens, qn 1-80 continuo,
217 respondidas + 4 anuladas oficiais, texto e canon 100%).

Correcoes nas fases avancadas (65 linhas de fase 2 + 19 de fase 3):
1. Remove 41 stubs em nivel de questao do CAD_VERDE (q40-80 da 2a etapa do
   TPS gravadas inteiras em question_text) — duplicatas das linhas item-level
   ja presentes na fase 1.
2. Remove 13 stubs de cabecalho (RASCUNHO) das provas escritas.
3. Promove para fase 3 (edital: discursivas de Direito, Historia, Economia):
   discursiva_direito (4), discursiva_historia (4), discursiva_economia (1,
   com disciplina corrompida 'Pnb = C + I + Tc ! Tu' -> Economia).
4. Frances (4a fase classificatoria): mantido com nota.

Uso: python ferramentas/extracoes_pontuais/fecha_2009.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARQUET = ROOT / "data" / "processed" / "questions.parquet"


def main() -> None:
    df = pd.read_parquet(PARQUET)
    p2 = df[(df.contest_id == "CACD_2009") & (df.phase == 2)]

    verde = p2[p2.source_file.str.contains("CAD_VERDE")]
    assert len(verde) == 41, f"esperava 41 stubs CAD_VERDE, achei {len(verde)}"
    df = df[~df.index.isin(verde.index)]
    print("CAD_VERDE (q40-80 duplicados) removidos:", len(verde))

    stubs = p2[
        p2.source_file.str.contains(
            "ECONOMIA_3a_fase|GEOGRAFIA_3a_fase|INGLES_3a_fase|discursiva_ingles__1b4551f8",
            regex=True,
        )
    ]
    assert len(stubs) == 13, f"esperava 13 stubs, achei {len(stubs)}"
    df = df[~df.index.isin(stubs.index)]
    print("stubs de cabecalho removidos:", len(stubs))

    for pat, disc in (
        ("discursiva_direito__cd14d6fb", "Direito"),
        ("discursiva_historia__2725acde", "História do Brasil"),
        ("discursiva_economia__19aa5abd", "Economia"),
    ):
        sel = df[df.source_file.str.contains(pat)]
        assert len(sel) == 1 or "direito" in pat or "historia" in pat, (
            f"{pat}: {len(sel)} linhas"
        )
        df.loc[sel.index, "phase"] = 3
        df.loc[sel.index, "stage"] = "terceira_fase"
        df.loc[sel.index, "discipline"] = disc
        df.loc[sel.index, "notes"] = (
            "promovida de fase 2 para 3 (edital); disciplina corrigida"
        )
        print(f"{disc}: {len(sel)} linha(s) promovida(s)")

    fr = df[df.source_file.str.contains("FRANCES_4a_fase")]
    df.loc[fr.index, "notes"] = "4a fase (classificatoria) — prova inteira em 1 linha"
    print("Frances anotado:", len(fr))

    df.to_parquet(PARQUET, index=False)
    chk = df[df.contest_id == "CACD_2009"]
    print("2009 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))


if __name__ == "__main__":
    main()
