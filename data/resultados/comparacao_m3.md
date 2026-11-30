# Comparação de métodos — Backtesting por tema (M3)

> Protocolo v1 (`docs/referencia/protocolo-avaliacao.md`) · taxonomia v6 ·
> 9 folds (X = 2017–2025, treino ≤ X, teste X+1) · K = temas da edição de teste.
> Gerado em 30/11/2026 por `evaluation/run.py`.

## 1. Métricas com IC 95% (bootstrap, 2.000 reamostragens sobre os folds)

| Método | Precision@K [IC95] | Recall@K [IC95] | F1@K | NDCG@K | MAP@K |
|---|---|---|---|---|---|
| `aleatório` | 0.9255 [0.9048; 0.9492] | 0.9255 | 0.9255 [0.9048; 0.9464] | 0.9262 | 0.8641 |
| `frequência` | 0.9346 [0.9064; 0.9612] | 0.9346 | 0.9346 [0.9067; 0.9586] | 0.9462 | 0.9064 |
| `recência_ponderada` | 0.9346 [0.9074; 0.9591] | 0.9346 | 0.9346 [0.9073; 0.9591] | 0.9490 | 0.9130 |
| `recência` | 0.9374 [0.9097; 0.9644] | 0.9222 | 0.9296 [0.9032; 0.9537] | 0.9357 | 0.8839 |
| `markov` | 0.9375 [0.9103; 0.9641] | 0.9223 | 0.9297 [0.9087; 0.9487] | 0.9400 | 0.8894 |
| `oráculo` | 1.0000 [1.0000; 1.0000] | 1.0000 | 1.0000 [1.0000; 1.0000] | 1.0000 | 1.0000 |

## 2. Teste pareado vs. o melhor baseline (Precision@K)

Melhor baseline: **`markov`**.

| Método | Diferença de P@K | IC 95% |
|---|---:|---|
| `frequência` | +0.0029 | [-0.0072; +0.0131] — não significativa |
| `recência` | +0.0001 | [-0.0131; +0.0127] — não significativa |
| `recência_ponderada` | +0.0029 | [-0.0069; +0.0129] — não significativa |

> IC da diferença excluindo 0 = diferença significativa (com 9 folds, raro).

## 3. Sensibilidade de K — Precision@K fixo (qualidade do ranqueamento)

| Método | P@10 | P@20 |
|---|---:|---:|
| `oráculo` | 0.8889 | 0.8889 |
| `frequência` | 0.8778 | 0.8500 |
| `recência` | 0.8667 | 0.8444 |
| `markov` | 0.8667 | 0.8444 |
| `recência_ponderada` | 0.8667 | 0.8722 |
| `logreg` | 0.8778 | 0.8667 |
| `hgb` | 0.8778 | 0.8778 |
| `aleatório` | 0.9020 | 0.9085 |

### Leitura honesta

1. **A tarefa é prever os 3–5 temas ausentes**: ~37 dos 40 temas caem em toda edição,
   então o piso aleatório já acerta ~89% em P@K = temas da edição.
2. **Os baselines ranqueiam pior que o aleatório no topo** (P@10 0,82–0,86 vs 0,90):
   a ordem por frequência/recência põe primeiro temas que nem sempre caem.
3. **9 folds** → ICs largos; nenhuma diferença entre baselines é significativa.
4. O valor de um modelo do M4 se medirá contra o **Markov** (melhor baseline) e
   contra o **aleatório** no P@10/P@20 (qualidade do topo do ranqueamento).

---

*Limitações (obrigatórias): 9 folds; concordância da taxonomia 100% na amostra de 50 (M2.5, v6, seed 2028);
temas raros não observados no treino; eras de banca distintas.*