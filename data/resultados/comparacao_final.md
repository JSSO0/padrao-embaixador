# Tabela final — Modelos × Baselines (M4.6)

> Protocolo v1 · taxonomia v6 · 9 folds (X = 2017–2025, treino ≤ X, teste X+1) ·
> K = temas da edição de teste. IC 95% por bootstrap (2.000 reamostragens sobre os folds).
> Gerado por `evaluation/comparacao_final.py`.

## 1. Global (médias dos 9 folds)

| Método | Precision@K [IC95] | Recall@K | F1@K | NDCG@K | MAP@K | P@10 | P@20 |
|---|---|---:|---:|---:|---:|---:|---:|
| `aleatório` | 0.9255 [0.9048; 0.9492] | 0.9255 | 0.9255 | 0.9262 | 0.8641 | 0.9020 | 0.9085 |
| `frequência` | 0.9185 [0.8940; 0.9426] | 0.9185 | 0.9185 | 0.9462 | 0.9064 | 0.8778 | 0.8500 |
| `recência` | 0.9342 [0.9068; 0.9610] | 0.9190 | 0.9264 | 0.9357 | 0.8839 | 0.8667 | 0.8444 |
| `recência_ponderada` | 0.9185 [0.8945; 0.9429] | 0.9185 | 0.9185 | 0.9490 | 0.9130 | 0.8667 | 0.8722 |
| `markov` | 0.9375 [0.9103; 0.9641] | 0.9223 | 0.9297 | 0.9400 | 0.8894 | 0.8667 | 0.8444 |
| `logreg` | 0.8927 [0.8680; 0.9174] | 0.8927 | 0.8927 | 0.9534 | 0.9184 | 0.8778 | 0.8667 |
| `hgb` | 0.8927 [0.8682; 0.9174] | 0.8927 | 0.8927 | 0.9499 | 0.9165 | 0.8778 | 0.8778 |
| `oráculo` | 1.0000 [1.0000; 1.0000] | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.8889 | 0.8889 |

## 2. Por disciplina (médias dos 9 folds)

| Disciplina | Método | Precision_d | Recall_d [IC95] |
|---|---|---:|---|
| Língua Portuguesa | `frequência` | 0.9107 | 1.0000 [1.0000; 1.0000] |
| Língua Portuguesa | `recência_ponderada` | 0.9048 | 0.9750 [0.9250; 1.0000] |
| Língua Portuguesa | `markov` | 0.9077 | 0.9613 [0.9077; 1.0000] |
| Língua Portuguesa | `logreg` | 0.9107 | 1.0000 [1.0000; 1.0000] |
| Língua Portuguesa | `hgb` | 0.8988 | 0.9155 [0.8560; 0.9792] |
|---|---|---:|---|
| Política Internacional | `frequência` | 0.9688 | 0.6792 [0.5905; 0.7679] |
| Política Internacional | `recência_ponderada` | 0.9375 | 0.8440 [0.7548; 0.9256] |
| Política Internacional | `markov` | 0.9301 | 0.7804 [0.6756; 0.8929] |
| Política Internacional | `logreg` | 0.9437 | 0.7744 [0.7089; 0.8304] |
| Política Internacional | `hgb` | 0.9333 | 0.8411 [0.7940; 0.8946] |
|---|---|---:|---|
| História Mundial | `frequência` | 0.8958 | 1.0000 [1.0000; 1.0000] |
| História Mundial | `recência_ponderada` | 0.9125 | 0.9542 [0.8875; 1.0000] |
| História Mundial | `markov` | 0.9125 | 0.9542 [0.8875; 1.0000] |
| História Mundial | `logreg` | 0.9167 | 0.9792 [0.9375; 1.0000] |
| História Mundial | `hgb` | 0.8917 | 0.9750 [0.9250; 1.0000] |
|---|---|---:|---|
| Língua Inglesa | `frequência` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Língua Inglesa | `recência_ponderada` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Língua Inglesa | `markov` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Língua Inglesa | `logreg` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Língua Inglesa | `hgb` | 1.0000 | 0.9583 [0.8750; 1.0000] |
|---|---|---:|---|
| História do Brasil | `frequência` | 0.9375 | 0.9792 [0.9375; 1.0000] |
| História do Brasil | `recência_ponderada` | 0.9542 | 0.9375 [0.8750; 0.9792] |
| História do Brasil | `markov` | 0.9542 | 0.9167 [0.8333; 1.0000] |
| História do Brasil | `logreg` | 0.9375 | 0.9583 [0.8958; 1.0000] |
| História do Brasil | `hgb` | 0.9375 | 0.9375 [0.8750; 0.9792] |
|---|---|---:|---|
| Economia | `frequência` | 0.9688 | 1.0000 [1.0000; 1.0000] |
| Economia | `recência_ponderada` | 0.9688 | 1.0000 [1.0000; 1.0000] |
| Economia | `markov` | 0.9688 | 1.0000 [1.0000; 1.0000] |
| Economia | `logreg` | 0.9688 | 1.0000 [1.0000; 1.0000] |
| Economia | `hgb` | 0.9688 | 1.0000 [1.0000; 1.0000] |
|---|---|---:|---|
| Geografia | `frequência` | 0.8875 | 0.9271 [0.8542; 1.0000] |
| Geografia | `recência_ponderada` | 0.9083 | 0.8854 [0.8229; 0.9479] |
| Geografia | `markov` | 0.9375 | 0.9167 [0.8333; 1.0000] |
| Geografia | `logreg` | 0.9167 | 0.8917 [0.8083; 0.9750] |
| Geografia | `hgb` | 0.9167 | 0.9125 [0.8500; 0.9792] |
|---|---|---:|---|
| Direito | `frequência` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Direito | `recência_ponderada` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Direito | `markov` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Direito | `logreg` | 1.0000 | 1.0000 [1.0000; 1.0000] |
| Direito | `hgb` | 1.0000 | 1.0000 [1.0000; 1.0000] |

## 3. Por tema — onde `logreg` ganha ou perde de `markov`

Recall do tema = % dos folds em que o tema caiu e estava no top-K do método (só temas que caíram em ≥ 3 folds).

### Onde `logreg` ganha

| Tema | n folds caiu | R logreg | R markov | Δ |
|---|---:|---:|---:|---:|
| `Política Internacional/segurança_internacional` | 8 | 1.00 | 0.50 | +0.50 |
| `Língua Portuguesa/reescrita` | 6 | 1.00 | 0.67 | +0.33 |
| `História do Brasil/república_velha` | 6 | 0.83 | 0.67 | +0.17 |
| `Política Internacional/política_externa_brasileira` | 7 | 0.71 | 0.57 | +0.14 |
| `História Mundial/guerra_fria` | 7 | 1.00 | 0.86 | +0.14 |

### Onde `logreg` perde

| Tema | n folds caiu | R logreg | R markov | Δ |
|---|---:|---:|---:|---:|
| `Política Internacional/guerra_fria` | 5 | 0.00 | 0.80 | -0.80 |
| `Política Internacional/meio_ambiente` | 7 | 0.43 | 0.71 | -0.29 |
| `Geografia/agricultura` | 8 | 0.75 | 1.00 | -0.25 |
| `Geografia/meio_ambiente` | 5 | 0.40 | 0.60 | -0.20 |
| `Direito/constitucional` | 8 | 1.00 | 1.00 | +0.00 |

## 4. Interpretação — quais features importam (M4.7)

> Ajuste no treino do fold X=2025 (anos ≤ 2025, n = 860); avaliação fora da amostra (2026, n = 43).

### Regressão logística — coeficientes padronizados (top 8 em |valor|)

| Feature | Coeficiente |
|---|---:|
| `freq_acumulada` | +1.543 |
| `disc_Língua Portuguesa` | +1.037 |
| `disc_História Mundial` | +0.910 |
| `streak` | -0.891 |
| `disc_Economia` | +0.879 |
| `disc_Política Internacional` | +0.871 |
| `disc_Geografia` | +0.821 |
| `disc_Língua Inglesa` | +0.802 |

### HistGradientBoosting — importância por permutação (top 8)

| Feature | Importância |
|---|---:|
| `n_itens_3` | 0.0481 |
| `freq_era` | 0.0256 |
| `disc_Política Internacional` | 0.0248 |
| `n_itens_1` | 0.0178 |
| `streak` | 0.0163 |
| `tendencia` | 0.0132 |
| `n_itens_2` | 0.0078 |
| `disc_História Mundial` | 0.0054 |

## 5. Desfecho (M4)

Ver `docs/MAPA-DO-PROJETO.md` §4 — leitura honesta atualizada com esta tabela.

---

*Limitações: 9 folds (ICs largos); taxonomia por regras fixas (concordância 100% na amostra de 50, seed 2028);
eras de banca distintas; modelos por probabilidade recalibráveis (ver `calibracao_m4.md`).*