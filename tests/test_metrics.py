# -*- coding: utf-8 -*-
"""M5.3 — Testes das métricas @K do protocolo de avaliação."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.metrics import f1_at_k, map_k, ndcg_at_k, precision_at_k, recall_at_k


ACTUAL = {"A", "B", "C"}


def test_precision_perfeita():
    assert precision_at_k({"A", "B", "C"}, ACTUAL, 3) == 1.0


def test_precision_com_erro():
    # top-2 = A (caiu) e X (não caiu) → 0,5
    assert precision_at_k({"A", "X"}, ACTUAL, 2) == 0.5


def test_precision_vazia():
    assert precision_at_k(set(), ACTUAL, 3) == 0.0


def test_recall_tudo_previsto():
    assert recall_at_k({"A", "B", "C", "X"}, ACTUAL, 4) == 1.0


def test_recall_parcial():
    assert recall_at_k({"A", "X"}, ACTUAL, 2) == 1 / 3


def test_f1_consistente():
    p = precision_at_k({"A", "X"}, ACTUAL, 2)
    r = recall_at_k({"A", "X"}, ACTUAL, 2)
    assert f1_at_k({"A", "X"}, ACTUAL, 2) == 2 * p * r / (p + r)


def test_ndcg_ordem_importa():
    bom = ndcg_at_k(["A", "X", "Y"], ACTUAL, 3)
    ruim = ndcg_at_k(["X", "Y", "A"], ACTUAL, 3)
    assert bom > ruim


def test_map_oraculo():
    assert map_k(["A", "B", "C"], ACTUAL, 3) == 1.0
    # só o 3º acerta → AP = (1/3) / min(R, K) = 1/9 (AP padrão)
    assert abs(map_k(["X", "Y", "A"], ACTUAL, 3) - 1 / 9) < 1e-9
