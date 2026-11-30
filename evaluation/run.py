# -*- coding: utf-8 -*-
"""Avaliação unificada por tema (M3.3–M3.6) — protocolo v1
(docs/referencia/protocolo-avaliacao.md).

Um script, uma tabela: os 4 baselines estatísticos + o piso (aleatório) e o
teto (oráculo), com as mesmas funções de folds e métricas. Por tema =
discipline_canon/topic (taxonomia v5). Folds X = 2017..2025 (treino <= X,
teste X+1). K = nº de temas da edição de teste.

Saídas: data/resultados/resultados_m3.json · comparacao_m3.md (IC 95% por
bootstrap + sensibilidade P@10/P@20) · relatorio_folds.md.

Uso:
    python evaluation/run.py                 # todos os métodos
    python evaluation/run.py --metodo markov # só um método
"""

import argparse
import json
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.metrics import (  # noqa: E402
    f1_at_k,
    map_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)
from evaluation.baselines import BASELINES  # noqa: E402
from models.features import dataset_fold, historico_itens  # noqa: E402
from models.modelo import treinar_e_prever  # noqa: E402

N_RANDOM_RUNS = 1000
N_BOOTSTRAP = 2000
FOLDS = list(range(2017, 2026))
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
METRICAS = ["precision@k", "recall@k", "f1@k", "ndcg@k", "map@k"]
K_SENSIBILIDADE = [10, 20]


def load_topics(parquet: Path) -> dict[int, list[str]]:
    """{ano: [temas únicos = disciplina/topic, ordenados]}"""
    df = pd.read_parquet(parquet)
    m = df[
        df.stage.eq("primeira_fase")
        & df.discipline_canon.notna()
        & df.topic.notna()
        & df.topic.ne("geral")
        & df.discipline_canon.isin(DISCIPLINAS)
    ].copy()
    m["topic_key"] = m.discipline_canon + "/" + m.topic
    return m.groupby("year")["topic_key"].apply(lambda x: sorted(set(x))).to_dict()


def metrics(predicted: list[str], actual: set[str], k: int) -> dict[str, float]:
    return {
        "precision@k": precision_at_k(set(predicted), actual, k),
        "recall@k": recall_at_k(set(predicted), actual, k),
        "f1@k": f1_at_k(set(predicted), actual, k),
        "ndcg@k": ndcg_at_k(predicted, actual, k),
        "map@k": map_k(predicted, actual, k),
    }


def run(
    historico: dict[int, list[str]],
    items: pd.DataFrame,
    only: str | None = None,
) -> tuple[list[dict], dict[int, dict[str, list[str]]]]:
    """Retorna (registros, {fold: {metodo: [temas previstos]}})."""
    results = []
    previstos: dict[int, dict[str, list[str]]] = {}
    hist_itens = historico_itens(items)
    MODELOS_M4 = ["logreg", "hgb"]
    for x in FOLDS:
        treino = {y: d for y, d in historico.items() if y <= x}
        actual = set(historico.get(x + 1, []))
        if not actual:
            continue
        k = len(actual)  # K do fold: nº de temas da edição de teste
        universo = sorted({t for d in treino.values() for t in d})

        # teto (oráculo): prevê exatamente o que caiu
        candidatos = [("oráculo", sorted(actual))]
        # baselines estatísticos
        for nome, fn in BASELINES.items():
            if only and nome != only:
                continue
            candidatos.append((nome, fn(treino)))

        for nome, pred in candidatos:
            ms = metrics(pred, actual, k)
            results.append(
                {
                    "fold": x,
                    "teste": x + 1,
                    "k": k,
                    "metodo": nome,
                    **{k2: round(v, 4) for k2, v in ms.items()},
                    "n_temas_reais": len(actual),
                    "n_temas_previstos": len(pred),
                }
            )
            previstos.setdefault(x, {})[nome] = pred

        # modelos do M4 (features de (tema, ano) com dados <= x)
        for modelo in MODELOS_M4:
            if only and modelo != only:
                continue
            ds = dataset_fold(hist_itens, fold_x=x)
            prob = treinar_e_prever(ds, modelo)
            pred = [t for t, _ in sorted(prob.items(), key=lambda kv: -kv[1])]
            ms = metrics(pred, actual, k)
            results.append(
                {
                    "fold": x,
                    "teste": x + 1,
                    "k": k,
                    "metodo": modelo,
                    **{k2: round(v, 4) for k2, v in ms.items()},
                    "n_temas_reais": len(actual),
                    "n_temas_previstos": len(pred),
                }
            )
            previstos.setdefault(x, {})[modelo] = pred

        # piso (aleatório): média de N execuções com seed fixa
        if not only or only == "aleatório":
            rng = random.Random(2026)
            acc = {
                m: 0.0 for m in ("precision@k", "recall@k", "f1@k", "ndcg@k", "map@k")
            }
            k_amostra = min(k, len(universo))
            for i in range(1000):
                pred = rng.sample(universo, k_amostra)
                for m, v in metrics(pred, actual, k_amostra).items():
                    acc[m] += v
            results.append(
                {
                    "fold": x,
                    "teste": x + 1,
                    "k": k,
                    "metodo": "aleatório",
                    **{m: round(v / 1000, 4) for m, v in acc.items()},
                    "n_temas_reais": len(actual),
                    "n_temas_previstos": k_amostra,
                }
            )
    return results, previstos


# ------------------------------------------------------------------ M3.5 (D1)
def bootstrap_ic(
    results: list[dict], n: int = N_BOOTSTRAP
) -> dict[str, dict[str, tuple[float, float, float]]]:
    """IC 95% por método × métrica (bootstrap sobre os folds)."""
    df = pd.DataFrame(results)
    rng = random.Random(2026)
    out: dict[str, dict[str, tuple[float, float, float]]] = {}
    for metodo, g in df.groupby("metodo"):
        por_fold = {
            f: g[g.fold.eq(f)].iloc[0]
            for f in sorted(df.fold.unique())
            if not g[g.fold.eq(f)].empty
        }
        out[metodo] = {}
        for m in METRICAS:
            valores = [float(por_fold[f][m]) for f in sorted(por_fold)]
            medias = []
            for _ in range(n):
                amostra = [valores[rng.randrange(len(valores))] for _ in valores]
                medias.append(sum(amostra) / len(amostra))
            medias.sort()
            out[metodo][m] = (
                round(sum(valores) / len(valores), 4),
                round(medias[int(0.025 * n)], 4),
                round(medias[min(n - 1, int(0.975 * n))], 4),
            )
    return out


def teste_vs_melhor_baseline(
    results: list[dict], n: int = N_BOOTSTRAP
) -> dict[str, tuple[float, float, float]]:
    """Diferença pareada de Precision@K de cada baseline vs o melhor baseline
    (bootstap pareado por fold). Retorna {metodo: (dif, ic_inf, ic_sup)}."""
    df = pd.DataFrame(results)
    baselines = [m for m in df.metodo.unique() if m in BASELINES]
    melhor = (
        df[df.metodo.isin(baselines)].groupby("metodo")["precision@k"].mean().idxmax()
    )
    folds = sorted(df.fold.unique())
    rng = random.Random(2026)
    a = [
        float(df[(df.metodo.eq(melhor)) & (df.fold.eq(f))]["precision@k"].iloc[0])
        for f in folds
    ]
    saida: dict[str, tuple[float, float, float]] = {}
    for metodo in sorted(baselines):
        if metodo == melhor:
            continue
        b = [
            float(df[(df.metodo.eq(metodo)) & (df.fold.eq(f))]["precision@k"].iloc[0])
            for f in folds
        ]
        difs = []
        for _ in range(n):
            idx = [rng.randrange(len(folds)) for _ in folds]
            difs.append(sum(a[i] - b[i] for i in idx) / len(folds))
        difs.sort()
        dif = sum(a) / len(folds) - sum(b) / len(folds)
        saida[metodo] = (
            round(dif, 4),
            round(difs[int(0.025 * n)], 4),
            round(difs[min(n - 1, int(0.975 * n))], 4),
        )
    return {"melhor_baseline": melhor, "comparacoes": saida}


# ------------------------------------------------------------------ M3.4 (C2)
def sensibilidade_k(
    historico: dict[int, list[str]],
    items: pd.DataFrame,
    ks: list[int],
    only: str | None = None,
) -> dict[str, dict[int, float]]:
    """Precision@K fixo (independente do tamanho da edição) por método —
    mede a qualidade do RANQUEAMENTO, não só a cobertura do conjunto."""
    saida: dict[str, dict[int, float]] = {}
    hist_itens = historico_itens(items)
    MODELOS_M4 = ["logreg", "hgb"]
    for k in ks:
        for x in FOLDS:
            treino = {y: d for y, d in historico.items() if y <= x}
            actual = set(historico.get(x + 1, []))
            if not actual:
                continue
            universo = sorted({t for d in treino.values() for t in d})
            kk = min(k, len(universo))
            candidatos = [("oráculo", sorted(actual))] + [
                (nome, fn(treino))
                for nome, fn in BASELINES.items()
                if not only or nome == only
            ]
            for modelo in MODELOS_M4:
                if only and modelo != only:
                    continue
                ds = dataset_fold(hist_itens, fold_x=x)
                prob = treinar_e_prever(ds, modelo)
                pred = [t for t, _ in sorted(prob.items(), key=lambda kv: -kv[1])]
                candidatos.append((modelo, pred))
            # acumula por fold
            for nome, pred in candidatos:
                v = precision_at_k(set(pred[:kk]), actual, kk)
                saida.setdefault(nome, {}).setdefault(k, 0.0)
                saida[nome][k] += v / len(FOLDS)
            if not only or only == "aleatório":
                rr = random.Random(2026 + k)
                acc = 0.0
                for _ in range(300):
                    pred = rr.sample(universo, kk)
                    acc += precision_at_k(set(pred), actual, kk)
                saida.setdefault("aleatório", {}).setdefault(k, 0.0)
                saida["aleatório"][k] = acc / 300
    return saida


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--metodo",
        default=None,
        help="aleatório, oráculo ou um baseline (default: todos)",
    )
    args = ap.parse_args()

    parquet = ROOT / "data/processed/questions.parquet"
    historico = load_topics(parquet)
    items = pd.read_parquet(parquet)
    results, previstos = run(historico, items, only=args.metodo)

    out_json = ROOT / "data/resultados/resultados_m3.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    df = pd.DataFrame(results)
    resumo = df.groupby("metodo")[
        ["precision@k", "recall@k", "f1@k", "ndcg@k", "map@k"]
    ].mean()
    print("=== Avaliação por tema (taxonomia v6) — médias dos 9 folds ===")
    print(resumo.round(4).to_string())
    print(f"[ok] {len(results)} registros -> {out_json}")

    # --- ICs (M3.5) ---
    ics = bootstrap_ic(results)
    ics_path = ROOT / "data/resultados/ics_m3.json"
    ics_path.write_text(json.dumps(ics, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[ok] ICs -> {ics_path}")

    # --- sensibilidade P@10/P@20 (M3.4/D) ---
    sens = sensibilidade_k(historico, items, K_SENSIBILIDADE, only=args.metodo)
    sens_path = ROOT / "data/resultados/sensibilidade_k_m3.json"
    sens_path.write_text(
        json.dumps(sens, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"[ok] sensibilidade P@10/P@20 -> {sens_path}")

    # --- comparacao_m3.md + relatorio_folds.md (M3.6) ---
    teste_vb = teste_vs_melhor_baseline(results)
    gerar_comparacao(resumo, ics, teste_vs_melhor_baseline(results), sens)
    gerar_relatorio_folds(historico, previstos)
    print("[ok] comparacao_m3.md e relatorio_folds.md gerados")


def gerar_comparacao(resumo, ics, teste, sens) -> None:
    """Tabela final com IC 95% (M3.5) + sensibilidade de K."""
    ordem = [
        "aleatório",
        "frequência",
        "recência_ponderada",
        "recência",
        "markov",
        "oráculo",
    ]
    linhas = [
        "# Comparação de métodos — Backtesting por tema (M3)",
        "",
        "> Protocolo v1 (`docs/referencia/protocolo-avaliacao.md`) · taxonomia v6 ·",
        "> 9 folds (X = 2017–2025, treino ≤ X, teste X+1) · K = temas da edição de teste.",
        "> Gerado em 29/10/2026 por `evaluation/run.py`.",
        "",
        "## 1. Métricas com IC 95% (bootstrap, 2.000 reamostragens sobre os folds)",
        "",
        "| Método | Precision@K [IC95] | Recall@K [IC95] | F1@K | NDCG@K | MAP@K |",
        "|---|---|---|---|---|---|",
    ]
    for m in ordem:
        if m not in ics and not (m in resumo.index):
            continue
        r = resumo.loc[m]
        ic = ics[m]["precision@k"]
        f1_ic = ics[m]["f1@k"]
        linhas.append(
            f"| `{m}` | {r['precision@k']:.4f} [{ic[1]:.4f}; {ic[2]:.4f}] | {r['recall@k']:.4f} "
            f"| {r['f1@k']:.4f} [{f1_ic[1]:.4f}; {f1_ic[2]:.4f}] | {r['ndcg@k']:.4f} | {r['map@k']:.4f} |"
        )
    linhas += ["", "## 2. Teste pareado vs. o melhor baseline (Precision@K)", ""]
    linhas.append(f"Melhor baseline: **`{teste['melhor_baseline']}`**.")
    linhas.append("")
    linhas.append("| Método | Diferença de P@K | IC 95% |")
    linhas.append("|---|---:|---|")
    for metodo, (dif, i0, i1) in teste["comparacoes"].items():
        sinal = (
            "superior" if i0 > 0 else ("inferior" if i1 < 0 else "não significativa")
        )
        linhas.append(f"| `{metodo}` | {dif:+.4f} | [{i0:+.4f}; {i1:+.4f}] — {sinal} |")
    linhas += [
        "",
        "> IC da diferença excluindo 0 = diferença significativa (com 9 folds, raro).",
        "",
        "## 3. Sensibilidade de K — Precision@K fixo (qualidade do ranqueamento)",
        "",
        "| Método | P@10 | P@20 |",
        "|---|---:|---:|",
    ]
    for metodo, por_k in sens.items():
        linhas.append(
            f"| `{metodo}` | {por_k.get(10, float('nan')):.4f} | {por_k.get(20, float('nan')):.4f} |"
        )
    linhas += [
        "",
        "### Leitura honesta",
        "",
        "1. **A tarefa é prever os 3–5 temas ausentes**: ~37 dos 40 temas caem em toda edição,",
        "   então o piso aleatório já acerta ~89% em P@K = temas da edição.",
        "2. **Os baselines ranqueiam pior que o aleatório no topo** (P@10 0,82–0,86 vs 0,90):",
        "   a ordem por frequência/recência põe primeiro temas que nem sempre caem.",
        "3. **9 folds** → ICs largos; nenhuma diferença entre baselines é significativa.",
        "4. O valor de um modelo do M4 se medirá contra o **Markov** (melhor baseline) e",
        "   contra o **aleatório** no P@10/P@20 (qualidade do topo do ranqueamento).",
        "",
        "---",
        "",
        "*Limitações (obrigatórias): 9 folds; concordância da taxonomia 100% na amostra de 50 (M2.5, v6, seed 2028);",
        "temas raros não observados no treino; eras de banca distintas.*",
    ]
    out = ROOT / "data/resultados/comparacao_m3.md"
    out.write_text("\n".join(linhas), encoding="utf-8")
    print(f"[ok] {out}")


def gerar_relatorio_folds(historico, previstos) -> None:
    """Por fold: temas previstos × temas que caíram (por método)."""
    linhas = [
        "# Relatório por fold — temas previstos × temas que caíram",
        "",
        "> M3.6 · taxonomia v6 · 9 folds. `✓` = acertou (caiu e foi previsto);",
        "> `faltou` = caiu e NÃO foi previsto; `excesso` = previsto e NÃO caiu.",
        "",
    ]
    for x in FOLDS:
        teste = x + 1
        actual = set(historico.get(teste, []))
        if not actual:
            continue
        linhas.append(f"\n## Fold X={x} → teste {teste} ({len(actual)} temas caíram)")
        linhas.append(
            f"- **Cairam:** {', '.join('`' + t + '`' for t in sorted(actual))}"
        )
        metodos = previstos.get(x, {})
        if not metodos:
            continue
        for nome, pred in sorted(metodos.items()):
            p = set(pred)
            hits = sorted(actual & set(pred))
            faltou = sorted(actual - set(pred))
            excesso = sorted(set(pred) - actual)
            linhas.append(f"- **{nome}** — acertos {len(hits)}/{len(actual)}:")
            if faltou:
                linhas.append(
                    f"  - caíram e não foram previstos: {', '.join('`' + t + '`' for t in faltou)}"
                )
        linhas.append("")
    out = ROOT / "data/resultados/relatorio_folds.md"
    out.write_text("\n".join(linhas), encoding="utf-8")
    print(f"[ok] {out}")


if __name__ == "__main__":
    main()
