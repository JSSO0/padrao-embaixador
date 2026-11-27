"""Fecha o CACD_2010 parcialmente (correcao confiavel apenas).

A 1a fase ja esta fechada: 233 itens, qn 1-80 continuo, 231 respondidas +
2 anuladas oficiais, texto e canon 100%.

Correcoes:
1. Remove o blob PARTE_I_CAD_A_manha (prova objetiva inteira, 52k chars) —
   duplicata da fase 1.
2. Remove 2 stubs de rascunho de Ingles.
3. Promove para fase 3 (edital): discursiva_direito (4), discursiva_geografia (3).

Divida: 9 provas escritas (Direito Intl Publico, Economia, Frances, Geografia,
Historia do Brasil, Ingles, PI, Portugues) estao gravadas inteiras em 1 linha
cada, com text layer em CIPHER de glifos (a doenca CESPE 2010; precedentes:
ocr_3f_2010.py, emit_2010.py). Mantidas como carregadoras, rotuladas para OCR.

Uso: python ferramentas/extracoes_pontuais/fecha_2010.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARQUET = ROOT / "data" / "processed" / "questions.parquet"


def main() -> None:
    df = pd.read_parquet(PARQUET)
    p2 = df[(df.contest_id == "CACD_2010") & (df.phase == 2)]

    blob = p2[p2.source_file.str.contains("PARTE_I_2010_CAD_A_manha")]
    assert len(blob) == 1
    df = df[~df.index.isin(blob.index)]
    print("blob da prova objetiva (52k) removido")

    stubs = p2[p2.source_file.str.contains("discursiva_ingles__bad5cbe7")]
    assert len(stubs) == 2
    df = df[~df.index.isin(stubs.index)]
    print("stubs de rascunho de Ingles removidos:", len(stubs))

    for pat, disc in (
        ("discursiva_direito__3d2d59a7", "Direito"),
        ("discursiva_geografia__198bee46", "Geografia"),
    ):
        sel = df[df.source_file.str.contains(pat)]
        assert len(sel) > 0
        df.loc[sel.index, "phase"] = 3
        df.loc[sel.index, "stage"] = "terceira_fase"
        df.loc[sel.index, "discipline"] = disc
        df.loc[sel.index, "notes"] = (
            "promovida de fase 2 para 3 (edital); disciplina corrigida"
        )
        print(f"{disc}: {len(sel)} linhas promovidas")

    cipher = df[(df.contest_id == "CACD_2010") & (df.phase == 2) & df.notes.isna()]
    df.loc[cipher.index, "notes"] = (
        "prova escrita inteira em 1 linha; text layer em CIPHER de glifos — precisa OCR (CESPE 2010)"
    )
    print("provas cifradas anotadas:", len(cipher))

    df.to_parquet(PARQUET, index=False)
    chk = df[df.contest_id == "CACD_2010"]
    print("2010 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))


if __name__ == "__main__":
    main()
