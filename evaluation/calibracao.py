# -*- coding: utf-8 -*-
"""M4.5 — Calibração dos modelos (Brier, curva de confiabilidade, ECE).

Para cada fold (treino <= X, teste X+1), coleta as probabilidades previstas
por logreg/hgb e o rótulo real; mede Brier e ECE; compara com a versão
calibrada (isotônica via CalibratedClassifierCV) e com o no-skill (prever a
taxa base de acerto).

Saída: data/resultados/calibracao_m4.md + calibracao_m3.json
Uso: python evaluation/calibracao.py
"""

import io
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.run import FOLDS  # noqa: E402
from models.features import FEATURES, dataset_fold, historico_itens  # noqa: E402
from models.modelo import treinar_e_prever  # noqa: E402

N_BINS = 10


def brier(y: list[int], p: list[float]) -> float:
    return sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / len(y)


def ece(y: list[int], p: list[float], n_bins: int = N_BINS) -> float:
    """Expected Calibration Error (bins iguais por probabilidade prevista)."""
    bins: list[list[tuple[float, int]]] = [[] for _ in range(n_bins)]
    for pi, yi in zip(p, y):
        b = min(n_bins - 1, int(pi * n_bins))
        bins[b].append((pi, yi))
    e = 0.0
    for b in bins:
        if not b:
            continue
        mp = sum(pi for pi, _ in b) / len(b)
        fr = sum(yi for _, yi in b) / len(b)
        e += len(b) / len(y) * abs(fr - mp)
    return e


def curva_confiabilidade(
    y: list[int], p: list[float], n_bins: int = N_BINS
) -> list[dict]:
    bins: list[list[tuple[float, int]]] = [[] for _ in range(n_bins)]
    for pi, yi in zip(p, y):
        b = min(n_bins - 1, int(pi * n_bins))
        bins[b].append((pi, yi))
    out = []
    for b, celulas in enumerate(bins):
        if not celulas:
            continue
        out.append(
            {
                "faixa": f"[{b / n_bins:.1f}; {(b + 1) / n_bins:.1f})",
                "n": len(celulas),
                "prob_prevista_media": round(
                    sum(pi for pi, _ in celulas) / len(celulas), 4
                ),
                "taxa_real": round(sum(yi for _, yi in celulas) / len(celulas), 4),
            }
        )
    return out


def main() -> None:
    items = pd.read_parquet(ROOT / "data/processed/questions.parquet")
    hist_itens = historico_itens(items)

    from models.features import FEATURES  # noqa: E402

    dados: dict[str, dict[str, list]] = {}
    for x in FOLDS:
        ds = dataset_fold(hist_itens, fold_x=x)
        treino = ds[~ds.is_teste]
        teste = ds[ds.is_teste]
        if teste.empty:
            continue
        y = teste["cai"].astype(int).tolist()

        for modelo in ("logreg", "hgb"):
            probs = treinar_e_prever(ds, modelo)
            p = [float(probs[t]) for t in teste["topic_key"]]
            dados.setdefault(modelo, {"prob": [], "y": []})
            dados[modelo]["prob"] += p
            dados[modelo]["y"] += y

        # versão calibrada (isotônica, cv=3) — MESMAS features
        from sklearn.calibration import CalibratedClassifierCV
        from sklearn.ensemble import HistGradientBoostingClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler

        X_tr = treino[FEATURES].to_numpy(float)
        y_tr = treino["cai"].astype(int).to_numpy()
        X_te = teste[FEATURES].to_numpy(float)

        for nome, base in (
            (
                "logreg_calibrada",
                Pipeline(
                    [
                        ("sc", StandardScaler()),
                        (
                            "clf",
                            LogisticRegression(max_iter=1000, C=1.0, random_state=2026),
                        ),
                    ]
                ),
            ),
            (
                "hgb_calibrado",
                HistGradientBoostingClassifier(
                    max_iter=200, learning_rate=0.1, random_state=2026
                ),
            ),
        ):
            cal = CalibratedClassifierCV(base, method="isotonic", cv=3)
            cal.fit(X_tr, y_tr)
            p_cal = [float(v) for v in cal.predict_proba(X_te)[:, 1]]
            dados.setdefault(nome, {"prob": [], "y": []})
            dados[nome]["prob"] += p_cal
            dados[nome]["y"] += y

    resumo = {}
    for nome, d in dados.items():
        y, p = d["y"], d["prob"]
        resumo[nome] = {
            "brier": round(brier(y, p), 4),
            "ece": round(ece(y, p), 4),
            "n": len(y),
        }
        if nome == "logreg":
            resumo[nome]["curva"] = curva_confiabilidade(y, p)
    todos_y = [yi for d in dados.values() for yi in d["y"]]
    base_rate = sum(todos_y) / len(todos_y)
    resumo["no_skill (taxa base)"] = {
        "brier": round(base_rate * (1 - base_rate), 4),
        "n": len(todos_y),
        "base_rate": round(base_rate, 4),
    }

    out_json = ROOT / "data/resultados/calibracao_m3.json"
    out_json.write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                k: {kk: vv for kk, vv in v.items() if kk != "curva"}
                for k, v in resumo.items()
            },
            ensure_ascii=False,
            indent=1,
        )
    )

    linhas = [
        "# Calibração dos modelos — M4.5",
        "",
        "> Brier (menor = melhor; no-skill = p(1-p) da taxa base) e ECE (erro de",
        "> calibração esperado, 10 bins) sobre os 9 folds (teste X+1).",
        "> Gerado em 29/10/2026 por `evaluation/calibracao.py`.",
        "",
        "| Modelo | Brier | ECE | n |",
        "|---|---:|---:|---:|",
    ]
    for nome, r in resumo.items():
        linhas.append(
            f"| `{nome}` | {r['brier']:.4f} | {r.get('ece', 0):.4f} | {r['n']} |"
        )
    linhas += [
        "",
        "### Curva de confiabilidade (logística, 10 bins)",
        "",
        "| Faixa de prob. | n | Prob. prevista média | Taxa real |",
        "|---|---:|---:|---:|",
    ]
    for c in resumo.get("logreg", {}).get("curva", []):
        linhas.append(
            f"| {c['faixa']} | {c['n']} | {c['prob_prevista_media']:.4f} | {c['taxa_real']:.4f} |"
        )
    linhas += [
        "",
        "### Leitura",
        "",
        "- No-skill (prever a taxa base): Brier ≈ 0,073 — qualquer modelo precisa",
        "  ficar abaixo disso para ter algum sinal.",
        "- Brier muito acima do no-skill ou curva de confiabilidade desalinhada",
        "  da diagonal indicam miscalibração — os rankings continuam válidos,",
        "  mas as probabilidades não devem ser usadas como tais.",
    ]
    out_md = ROOT / "data/resultados/calibracao_m4.md"
    out_md.write_text("\n".join(linhas), encoding="utf-8")
    print(f"[ok] {out_md}")


if __name__ == "__main__":
    main()
