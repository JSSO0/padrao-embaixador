# -*- coding: utf-8 -*-
"""Modelos do M4: regressão logística e HistGradientBoosting (sklearn)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.features import FEATURES  # noqa: E402


def treinar_e_prever(ds: pd.DataFrame, modelo: str = "logreg") -> dict[str, float]:
    """Treina com anos <= X e devolve {tema_key: P(cai em X+1)}.

    ds: saída de models.features.dataset_fold (com is_teste e cai).
    """
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    treino = ds[~ds.is_teste]
    teste = ds[ds.is_teste]
    X_tr = treino[FEATURES].to_numpy(dtype=float)
    y_tr = treino["cai"].to_numpy(dtype=int)
    X_te = teste[FEATURES].to_numpy(dtype=float)

    if modelo == "logreg":
        pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=2026)),
            ]
        )
        pipe.fit(X_tr, y_tr)
        prob = pipe.predict_proba(X_te)[:, 1]
    elif modelo == "hgb":
        clf = HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.1, random_state=2026
        )
        clf.fit(X_tr, y_tr)
        prob = clf.predict_proba(X_te)[:, 1]
    else:
        raise ValueError(f"modelo desconhecido: {modelo}")

    out = teste[["topic_key"]].copy()
    out["prob"] = prob
    return out.set_index("topic_key")["prob"].to_dict()
