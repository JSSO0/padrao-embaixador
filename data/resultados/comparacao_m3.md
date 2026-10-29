# Comparação de métodos — Backtesting por tema (M3)

> Protocolo v1 (`docs/referencia/protocolo-avaliacao.md`) · taxonomia v5 ·
> 9 folds (X = 2017–2025, treino ≤ X, teste X+1) · K = temas da edição de teste.
> Gerado em 29/10/2026 por `evaluation/run.py`.

## 1. Métricas com IC 95% (bootstrap, 2.000 reamostragens sobre os folds)

| Método | Precision@K [IC95] | Recall@K [IC95] | F1@K | NDCG@K | MAP@K |
|---|---|---|---|---|---|
| `aleatório` | 0.8897 [0.8774; 0.9047] | 0.8897 | 0.8897 [0.8776; 0.9047] | 0.8904 | 0.8017 |
| `frequência` | 0.9057 [0.8810; 0.9298] | 0.9057 | 0.9057 [0.8812; 0.9277] | 0.9230 | 0.8643 |
| `recência_ponderada` | 0.9024 [0.8779; 0.9270] | 0.9024 | 0.9024 [0.8782; 0.9271] | 0.9287 | 0.8754 |
| `recência` | 0.9148 [0.8967; 0.9321] | 0.8998 | 0.9071 [0.8883; 0.9246] | 0.9124 | 0.8376 |
| `markov` | 0.9051 [0.8844; 0.9228] | 0.8960 | 0.9005 [0.8824; 0.9167] | 0.9169 | 0.8438 |
| `oráculo` | 1.0000 [1.0000; 1.0000] | 1.0000 | 1.0000 [1.0000; 1.0000] | 1.0000 | 1.0000 |

## 2. Teste pareado vs. o melhor baseline (Precision@K)

Melhor baseline: **`recência`**.

| Método | Diferença de P@K | IC 95% |
|---|---:|---|
| `frequência` | +0.0090 | [-0.0154; +0.0366] — não significativa |
| `markov` | +0.0097 | [-0.0042; +0.0233] — não significativa |
| `recência_ponderada` | +0.0124 | [-0.0139; +0.0402] — não significativa |

> IC da diferença excluindo 0 = diferença significativa (com 9 folds, raro).

## 3. Sensibilidade de K — Precision@K fixo (qualidade do ranqueamento)

| Método | P@10 | P@20 |
|---|---:|---:|
| `oráculo` | 0.8889 | 0.8889 |
| `frequência` | 0.8556 | 0.8444 |
| `recência` | 0.8556 | 0.8167 |
| `markov` | 0.8444 | 0.8167 |
| `recência_ponderada` | 0.8556 | 0.8444 |
| `logreg` | 0.8444 | 0.8556 |
| `hgb` | 0.8556 | 0.8556 |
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

*Limitações (obrigatórias): 9 folds; concordância da taxonomia ~85% (M2.5);
temas raros não observados no treino; eras de banca distintas.*