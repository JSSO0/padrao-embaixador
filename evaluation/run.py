# -*- coding: utf-8 -*-
"""Avaliação unificada por tema (M3.3/M3.4) — protocolo v1
(docs/referencia/protocolo-avaliacao.md).

Um script, uma tabela: os 4 baselines estatísticos + o piso (aleatório) e o
teto (oráculo), com as mesmas funções de folds e métricas. Por tema =
discipline_canon/topic (taxonomia v5). Folds X = 2017..2025 (treino <= X,
teste X+1). K = nº de temas da edição de teste.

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

N_RANDOM_RUNS = 1000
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


def run(historico: dict[int, list[str]], only: str | None = None) -> list[dict]:
    results = []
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
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--metodo",
        default=None,
        help="aleatório, oráculo ou um baseline (default: todos)",
    )
    args = ap.parse_args()

    historico = load_topics(ROOT / "data/processed/questions.parquet")
    results = run(historico, only=args.metodo)

    out_json = ROOT / "data/resultados/resultados_m3.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    df = pd.DataFrame(results)
    resumo = df.groupby("metodo")[
        ["precision@k", "recall@k", "f1@k", "ndcg@k", "map@k"]
    ].mean()
    print("=== Avaliação por tema (taxonomia v5) — médias dos 9 folds ===")
    print(resumo.round(4).to_string())
    print(f"[ok] {len(results)} registros -> {out_json}")


if __name__ == "__main__":
    main()
