# -*- coding: utf-8 -*-
"""Features por (tema, ano de teste) para o M4 — somente dados <= X.

Um (tema, ano alvo) vira uma linha de features construída a partir de:
  - ocorrências do tema em provas de ano <= X (n de itens por ano)
  - a era de banca do ano alvo (conhecida no edital, sem vazamento)
Sem vazamento por construção: nada aqui lê itens de ano > X.

Rótulo (supervisão): o tema caiu no ano alvo?
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

DISCIPLINAS = [
    "Língua Portuguesa",
    "Política Internacional",
    "História Mundial",
    "Língua Inglesa",
    "História do Brasil",
    "Economia",
    "Geografia",
    "Direito",
]
ERAS = ["CESPE", "IADES", "Cebraspe"]

FEATURES_NUM = [
    "freq_acumulada",
    "caiu_ultimo",
    "caiu_2anos",
    "caiu_3anos",
    "anos_desde_ultima",
    "n_itens_1",
    "n_itens_2",
    "n_itens_3",
    "tendencia",
    "streak",
    "freq_era",
]
FEATURES_ONE_HOT = [f"disc_{d}" for d in DISCIPLINAS] + [f"era_{e}" for e in ERAS]
FEATURES = FEATURES_NUM + FEATURES_ONE_HOT


def era_de(ano: int) -> str:
    """Era de banca de um ano (glossário do MAPA)."""
    if 2003 <= ano <= 2016:
        return "CESPE"
    if 2019 <= ano <= 2023:
        return "IADES"
    return "Cebraspe"  # 2017-18, 2024-26


def historico_itens(df: pd.DataFrame) -> pd.DataFrame:
    """(year, topic_key, disciplina, n_itens) por tema/ano — 1ª fase válida."""
    d = df.copy()
    d["topic_key"] = d.discipline_canon + "/" + d.topic
    m = (
        d.stage.eq("primeira_fase")
        & d.discipline_canon.notna()
        & d.topic.notna()
        & d.topic.ne("geral")
    )
    return (
        d[m]
        .groupby(["year", "topic_key", "discipline_canon"], as_index=False)
        .size()
        .rename(columns={"size": "n_itens"})
    )


def features_de(tema_key: str, ano_alvo: int, ocorrencias: dict[int, int]) -> dict:
    """Uma linha de features para (tema_key, ano_alvo).

    ocorrencias: {ano: n_itens} com ano < ano_alvo (o que se sabe antes).
    """
    window = list(range(2006, ano_alvo))
    total_anos = max(1, len(window))
    freq = sum(1 for y in window if ocorrencias.get(y, 0) > 0) / total_anos

    caiu = lambda ano: ocorrencias.get(ano, 0) > 0

    anos_desde = 999
    for y in range(ano_alvo - 1, 2003, -1):
        if caiu(y):
            anos_desde = ano_alvo - y
            break
    streak = 0
    for y in range(ano_alvo - 1, 2003, -1):
        if caiu(y):
            streak += 1
        else:
            break

    n1 = ocorrencias.get(ano_alvo - 1, 0)
    n2 = n1 + ocorrencias.get(ano_alvo - 2, 0)
    n3 = n2 + ocorrencias.get(ano_alvo - 3, 0)
    n6a = sum(ocorrencias.get(ano_alvo - i, 0) for i in (4, 5, 6))

    era = era_de(ano_alvo)
    anos_na_era = [y for y in window if era_de(y) == era]
    freq_era = sum(1 for y in anos_na_era if ocorrencias.get(y, 0) > 0) / max(
        1, len(anos_na_era)
    )

    return {
        "freq_acumulada": round(freq, 4),
        "caiu_ultimo": int(caiu(ano_alvo - 1)),
        "caiu_2anos": int(any(caiu(ano_alvo - i) for i in (1, 2))),
        "caiu_3anos": int(any(caiu(ano_alvo - i) for i in (1, 2, 3))),
        "anos_desde_ultima": anos_desde,
        "n_itens_1": n1,
        "n_itens_2": n2,
        "n_itens_3": n3,
        "tendencia": n3 - n6a,
        "streak": streak,
        "freq_era": round(freq_era, 4),
    }


def linha_completa(tema_key: str, ano_alvo: int, ocorrencias: dict[int, int]) -> dict:
    """Features + one-hot de disciplina e era + identificação."""
    disc = tema_key.split("/", 1)[0]
    feats = features_de(tema_key, ano_alvo, ocorrencias)
    era = era_de(ano_alvo)
    one_hot = {f"disc_{d}": int(d == disc) for d in DISCIPLINAS}
    one_hot.update({f"era_{e}": int(e == era) for e in ERAS})
    return {
        "topic_key": tema_key,
        "ano_alvo": ano_alvo,
        "disciplina": disc,
        "era": era,
        "cai": 0,  # preenchido pelo chamador (label)
        **feats,
        **one_hot,
    }


def dataset_fold(
    hist: pd.DataFrame, fold_x: int, anos_base: int = 2006
) -> pd.DataFrame:
    """Dataset supervisionado do fold: pares (tema, ano) de anos_base..fold_x
    (label = o tema caiu naquele ano) + linhas de previsão para fold_x + 1.

    Cada linha de treino usa apenas dados de ano < y (nada do próprio ano nem
    do futuro). Retorna linhas completas com colunas cai (label) e is_teste.
    """
    ocor_por_tema: dict[str, dict[int, int]] = {}
    disc_por_tema: dict[str, str] = {}
    for _, r in hist.iterrows():
        ocor_por_tema.setdefault(r["topic_key"], {})[int(r["year"])] = int(r["n_itens"])
        disc_por_tema[r["topic_key"]] = r["discipline_canon"]

    universo = sorted(ocor_por_tema)
    linhas: list[dict] = []
    for tema in universo:
        ocor = ocor_por_tema[tema]
        for y in range(anos_base, fold_x + 2):
            is_teste = y == fold_x + 1
            linha = linha_completa(tema, y, {a: n for a, n in ocor.items() if a < y})
            linha["cai"] = int(ocor.get(y, 0) > 0)
            linha["is_teste"] = is_teste
            linhas.append(linha)
    return pd.DataFrame(linhas)
