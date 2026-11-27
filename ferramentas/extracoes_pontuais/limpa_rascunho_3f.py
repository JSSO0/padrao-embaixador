"""Remove linhas de rascunho puro da 3a fase (2009/2010).

Sobrou da extracao de hoje: 22 linhas cujo texto e apenas a pagina de
rascunho do caderno do archive ("QUESTÃO N RASCUNHO x/y" + numeração +
cabeçalhos) — nenhum conteúdo de prova. Elas colidem por chave com as
questoes reais extraidas dos PDFs cursocacd (qa_duplicidade: 24 dups).

Uso: python ferramentas/extracoes_pontuais/limpa_rascunho_3f.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARQUET = ROOT / "data" / "processed" / "questions.parquet"


def main() -> None:
    df = pd.read_parquet(PARQUET)
    m = df.stage.eq("terceira_fase") & df.question_text.str.match(
        r"QUEST[ÃA]O \d+ RASCUNHO"
    )
    assert m.sum() == 22, f"esperava 22 linhas de rascunho, achei {m.sum()}"
    assert set(df[m].contest_id) == {"CACD_2009", "CACD_2010"}
    df = df[~m]
    df.to_parquet(PARQUET, index=False)
    print("linhas de rascunho puro removidas: 22")
    print(
        "2009/2010 fase 3 agora:",
        df[(df.contest_id.isin(["CACD_2009", "CACD_2010"])) & (df.phase == 3)]
        .groupby("contest_id")
        .size()
        .to_dict(),
    )


if __name__ == "__main__":
    main()
