# -*- coding: utf-8 -*-
"""M4.6/M4.7 — Tabela final (modelos × baselines) e interpretação.

D1: tabela global (de resultados_m3.json/ics_m3.json/sensibilidade_k_m3.json,
já regenerados pelo run.py) + quebra por disciplina e por tema (recall do
top-K por disciplina; K = temas da edição) com IC 95% por bootstrap (igual M3).
D2: coeficientes da logística (padronizados) e importâncias por permutação do
HGB — ajustados no treino do fold X=2025, avaliados fora da amostra (2026).

Saída: data/resultados/comparacao_final.md
Uso: python evaluation/comparacao_final.py
"""

import json
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.run import DISCIPLINAS, FOLDS, load_topics, run  # noqa: E402
from models.features import FEATURES, dataset_fold, historico_itens  # noqa: E402

RNG_SEED = 2026
PRINCIPAIS = [
    "frequência",
    "recência_ponderada",
    "markov",
    "logreg",
    "hgb",
]


def bootstrap_ic_valores(
    valores: list[float], n: int = 2000
) -> tuple[float, float, float]:
    """(média, ic_inf, ic_sup) por bootstrap sobre os folds."""
    rng = random.Random(RNG_SEED)
    medias = []
    for _ in range(n):
        amostra = [valores[rng.randrange(len(valores))] for _ in valores]
        medias.append(sum(amostra) / len(amostra))
    medias.sort()
    media = sum(valores) / len(valores)
    return (
        round(media, 4),
        round(medias[int(0.025 * n)], 4),
        round(medias[min(n - 1, int(0.975 * n))], 4),
    )


def main() -> None:
    parquet = ROOT / "data/processed/questions.parquet"
    items = pd.read_parquet(parquet)
    historico = load_topics(parquet)
    resultados = json.loads(
        (ROOT / "data/resultados/resultados_m3.json").read_text(encoding="utf-8")
    )
    ics = json.loads((ROOT / "data/resultados/ics_m3.json").read_text(encoding="utf-8"))
    sens = json.loads(
        (ROOT / "data/resultados/sensibilidade_k_m3.json").read_text(encoding="utf-8")
    )
    resumo = (
        pd.DataFrame(resultados)
        .groupby("metodo")[["precision@k", "recall@k", "f1@k", "ndcg@k", "map@k"]]
        .mean()
    )

    # --- D1: recalcular previstos por fold (reusa run()) ---
    _, previstos = run(historico, items)

    # por disciplina: recall e precision do top-K restrito à disciplina
    por_disc: dict[str, dict[str, dict[str, list[float]]]] = {}
    for x in FOLDS:
        actual = set(historico.get(x + 1, []))
        if not actual:
            continue
        k = len(actual)
        for metodo, pred in previstos.get(x, {}).items():
            top = set(pred[:k])
            for disc in DISCIPLINAS:
                act_d = {t for t in actual if t.split("/", 1)[0] == disc}
                if not act_d:
                    continue
                top_d = {t for t in top if t.split("/", 1)[0] == disc}
                r = len(top_d & act_d) / len(act_d)
                p = (len(top_d & act_d) / len(top_d)) if top_d else 0.0
                por_disc.setdefault(disc, {}).setdefault(
                    metodo, {"recall": [], "precision": []}
                )
                por_disc[disc][metodo]["recall"].append(r)
                por_disc[disc][metodo]["precision"].append(p)

    # por tema: em quantos folds caiu e quantos foi previsto (recall do tema)
    por_tema: dict[str, dict[str, list[int]]] = {}
    for x in FOLDS:
        actual = set(historico.get(x + 1, []))
        if not actual:
            continue
        k = len(actual)
        for metodo, pred in previstos.get(x, {}).items():
            top = set(pred[:k])
            if metodo == "logreg":
                for t in actual:
                    por_tema.setdefault(
                        t,
                        {
                            "caiu": [],
                            **{
                                m: [] for m in ("logreg", "hgb", "markov", "frequência")
                            },
                        },
                    )
                    por_tema[t]["caiu"].append(x)
            if metodo in ("logreg", "hgb", "markov", "frequência"):
                for t in actual:
                    por_tema.setdefault(
                        t,
                        {
                            "caiu": [],
                            **{
                                m: [] for m in ("logreg", "hgb", "markov", "frequência")
                            },
                        },
                    )
                    por_tema[t][metodo].append(1 if t in top else 0)

    # --- D2: interpretação (fit no treino do fold 2025, teste 2026) ---
    hist_itens = historico_itens(items)
    ds = dataset_fold(hist_itens, fold_x=FOLDS[-1])
    treino, teste = ds[~ds.is_teste], ds[ds.is_teste]

    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    X_tr = treino[FEATURES].to_numpy(float)
    y_tr = treino["cai"].astype(int).to_numpy()
    X_te = teste[FEATURES].to_numpy(float)
    y_te = teste["cai"].astype(int).to_numpy()

    pipe = Pipeline(
        [
            ("sc", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=RNG_SEED)),
        ]
    )
    pipe.fit(X_tr, y_tr)
    coefs = pipe.named_steps["clf"].coef_[0]

    hgb = HistGradientBoostingClassifier(
        max_iter=200, learning_rate=0.1, random_state=RNG_SEED
    )
    hgb.fit(X_tr, y_tr)
    pi = permutation_importance(hgb, X_te, y_te, n_repeats=30, random_state=RNG_SEED)

    # --- monta o relatório ---
    linhas = [
        "# Tabela final — Modelos × Baselines (M4.6)",
        "",
        "> Protocolo v1 · taxonomia v6 · 9 folds (X = 2017–2025, treino ≤ X, teste X+1) ·",
        "> K = temas da edição de teste. IC 95% por bootstrap (2.000 reamostragens sobre os folds).",
        "> Gerado por `evaluation/comparacao_final.py`.",
        "",
        "## 1. Global (médias dos 9 folds)",
        "",
        "| Método | Precision@K [IC95] | Recall@K | F1@K | NDCG@K | MAP@K | P@10 | P@20 |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    ordem = [
        "aleatório",
        "frequência",
        "recência",
        "recência_ponderada",
        "markov",
        "logreg",
        "hgb",
        "oráculo",
    ]
    for m in ordem:
        if m not in resumo.index:
            continue
        r = resumo.loc[m]
        ic = ics.get(m, {}).get("precision@k", (0, 0, 0))
        s = sens.get(m, {})
        p10 = f"{s['10']:.4f}" if "10" in s else "—"
        p20 = f"{s['20']:.4f}" if "20" in s else "—"
        linhas.append(
            f"| `{m}` | {r['precision@k']:.4f} [{ic[1]:.4f}; {ic[2]:.4f}] | {r['recall@k']:.4f} | {r['f1@k']:.4f} "
            f"| {r['ndcg@k']:.4f} | {r['map@k']:.4f} | {p10} | {p20} |"
        )

    linhas += ["", "## 2. Por disciplina (médias dos 9 folds)", ""]
    linhas.append("| Disciplina | Método | Precision_d | Recall_d [IC95] |")
    linhas.append("|---|---|---:|---|")
    for disc in DISCIPLINAS:
        metodos = por_disc.get(disc, {})
        if not metodos:
            continue
        for m in PRINCIPAIS:
            if m not in metodos:
                continue
            vals = metodos[m]["recall"]
            med, i0, i1 = bootstrap_ic_valores(vals)
            p = sum(metodos[m]["precision"]) / len(metodos[m]["precision"])
            linhas.append(
                f"| {disc} | `{m}` | {p:.4f} | {med:.4f} [{i0:.4f}; {i1:.4f}] |"
            )
        linhas.append("|---|---|---:|---|")
    if linhas[-1] == "|---|---|---:|---|":
        linhas.pop()

    linhas += [
        "",
        "## 3. Por tema — onde `logreg` ganha ou perde de `markov`",
        "",
        "Recall do tema = % dos folds em que o tema caiu e estava no top-K do método (só temas que caíram em ≥ 3 folds).",
        "",
    ]
    difs = []
    for t, d in por_tema.items():
        n = len(d["caiu"])
        if n < 3:
            continue
        rl = sum(d["logreg"]) / n
        rm = sum(d["markov"]) / n
        difs.append((rl - rm, t, n, rl, rm))
    difs.sort(reverse=True)
    linhas += [
        "### Onde `logreg` ganha",
        "",
        "| Tema | n folds caiu | R logreg | R markov | Δ |",
        "|---|---:|---:|---:|---:|",
    ]
    for dif, t, n, rl, rm in difs[:5]:
        linhas.append(f"| `{t}` | {n} | {rl:.2f} | {rm:.2f} | {dif:+.2f} |")
    linhas.append("")
    linhas += [
        "### Onde `logreg` perde",
        "",
        "| Tema | n folds caiu | R logreg | R markov | Δ |",
        "|---|---:|---:|---:|---:|",
    ]
    for dif, t, n, rl, rm in sorted(difs)[:5]:
        linhas.append(f"| `{t}` | {n} | {rl:.2f} | {rm:.2f} | {dif:+.2f} |")

    linhas += [
        "",
        "## 4. Interpretação — quais features importam (M4.7)",
        "",
        f"> Ajuste no treino do fold X=2025 (anos ≤ 2025, n = {len(treino)}); avaliação fora da amostra (2026, n = {len(teste)}).",
        "",
        "### Regressão logística — coeficientes padronizados (top 8 em |valor|)",
        "",
        "| Feature | Coeficiente |",
        "|---|---:|",
    ]
    pares = sorted(zip(FEATURES, coefs), key=lambda p: -abs(p[1]))[:8]
    for f, c in pares:
        linhas.append(f"| `{f}` | {c:+.3f} |")
    linhas += [
        "",
        "### HistGradientBoosting — importância por permutação (top 8)",
        "",
        "| Feature | Importância |",
        "|---|---:|",
    ]
    pares_h = sorted(zip(FEATURES, pi.importances_mean), key=lambda p: -p[1])[:8]
    for f, c in pares_h:
        linhas.append(f"| `{f}` | {c:.4f} |")

    linhas += [
        "",
        "## 5. Desfecho (M4)",
        "",
        "Ver `docs/MAPA-DO-PROJETO.md` §4 — leitura honesta atualizada com esta tabela.",
        "",
        "---",
        "",
        "*Limitações: 9 folds (ICs largos); taxonomia por regras fixas (concordância 100% na amostra de 50, seed 2028);",
        "eras de banca distintas; modelos por probabilidade recalibráveis (ver `calibracao_m4.md`).*",
    ]

    out = ROOT / "data/resultados/comparacao_final.md"
    out.write_text("\n".join(linhas), encoding="utf-8")
    print(f"[ok] {out}")


if __name__ == "__main__":
    main()
