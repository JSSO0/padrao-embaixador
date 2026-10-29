# -*- coding: utf-8 -*-
"""Teste de não-vazamento das features do M4 (M4.1).

Propriedade: as features de (tema, ano alvo) não mudam quando os itens de
anos posteriores ao fold são alterados/removidos — nada além de dados <= X
entra na linha.
"""

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location(
    "features_m4", ROOT / "models/features.py"
)
features = importlib.util.module_from_spec(spec)
spec.loader.exec_module(features)


# fixture: itens sintéticos de 3 temas em 2004-2018
def _itens(**ocorrencias):
    rows = []
    for tema, por_ano in ocorrencias.items():
        for ano, n in por_ano.items():
            for i in range(n):
                rows.append(
                    {
                        "stage": "primeira_fase",
                        "year": ano,
                        "topic_key": tema,
                        "topic": tema.split("/", 1)[1],
                        "discipline_canon": tema.split("/", 1)[0],
                    }
                )
    return pd.DataFrame(rows)


T = "História do Brasil/era_vargas"
OUTRA = "Economia/macroeconomia"


def test_features_invariantes_ao_futuro():
    """As features de (T, 2018) não mudam se itens de 2019+ forem alterados."""
    antes = _itens(**{T: {2016: 4, 2015: 2, 2014: 1}, OUTRA: {2016: 3, 2015: 2}})
    depois = _itens(**{T: {2016: 4, 2015: 2, 2014: 1}, OUTRA: {2019: 9, 2020: 8}})
    oc_a = _ocorrencias(features.historico_itens(antes), T)
    oc_b = _ocorrencias(features.historico_itens(depois), T)
    f_a = features.features_de(T, 2018, oc_a)
    f_b = features.features_de(T, 2018, oc_b)
    assert f_a == f_b


def _ocorrencias(hist: pd.DataFrame, tema: str) -> dict:
    sub = hist[hist.topic_key.eq(tema)]
    return {int(r["year"]): int(r["n_itens"]) for _, r in sub.iterrows()}


def test_dataset_fold_rotulos_e_corte():
    """Dataset do fold: treino so com anos <= X; linhas de teste = ano X+1."""
    hist = features.historico_itens(
        _itens(**{T: {2006: 4, 2017: 2}, OUTRA: {2007: 2, 2018: 3}})
    )
    ds = features.dataset_fold(hist, fold_x=2017)
    treino = ds[~ds.is_teste]
    teste = ds[ds.is_teste]
    # treino: nenhum dado do proprio ano vaza (todas as linhas <= 2017)
    assert treino.ano_alvo.max() == 2017
    assert teste.ano_alvo.unique().tolist() == [2018]
    # label de treino: T cai em 2006 e 2017; nao em 2008
    v = treino[treino.topic_key.eq(T)].set_index("ano_alvo")["cai"]
    assert v.loc[2006] == 1 and v.loc[2008] == 0 and v.loc[2017] == 1
    # teste: universo do treino (os 2 temas), rotulo de T em 2018 = 0 (ausente)
    assert len(teste) == 2 and teste.cai.sum() == 1  # apenas OUTRA caiu em 2018


def test_features_valores_conhecidos():
    oc = {2016: 4, 2015: 2, 2014: 0, 2013: 3}
    f = features.features_de("História do Brasil/era_vargas", 2017, oc)
    assert f["caiu_ultimo"] == 1
    assert f["anos_desde_ultima"] == 1
    assert f["n_itens_3"] == 6
    assert f["freq_acumulada"] == round(3 / 11, 4)  # 2006-2016: 2013, 2015, 2016
