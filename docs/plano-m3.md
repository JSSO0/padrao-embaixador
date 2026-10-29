# Plano do Marco 3 — Avaliação honesta

> Atividades necessárias para concluir o **M3** com sucesso.
> Fontes: [`MAPA-DO-PROJETO.md`](MAPA-DO-PROJETO.md) e [`ROADMAP.md`](ROADMAP.md). Elaborado em 29/10/2026.

---

## Spec (o que é "pronto")

**Objetivo:** um único jeito de medir (por tema), que valha para todos os modelos do M4 — e que ninguém possa acusar de vazamento.

**Estado atual:** 3 scripts de backtest — `backtest.py` (por disciplina, saturado: quase todas as disciplinas caem em todas as provas → 0,97 trivial), `backtest_temas.py` (por tema, o único que mede predição de verdade) e `backtest_tfidf.py` (lê a prova X+1 = vazamento, o "0,90" inválido). Baselines: frequência, recência, Markov, recência_ponderada. Sem piso/teto, sem IC, 3 scripts separados.

**Critério de sucesso (definição de pronto):**
- Os 4 baselines + **aleatório (piso)** + **oráculo (teto)** rodam **por tema** em `evaluation/run.py`, com o mesmo código de folds e métricas
- Todo número publicado tem **IC 95%** (bootstrap sobre os folds)
- `backtest_tfidf.py` fora da comparação; nenhum relatório cita o 0,90 como previsor
- Protocolo escrito e aprovado em `docs/referencia/protocolo-avaliacao.md`
- Relatório por fold publicado em `data/resultados/relatorio_folds.md`

**Fora de escopo:** modelos além dos baselines (M4), features, calibração.

---

## Decisões de método (a fixar no protocolo)

| Decisão | Escolha | Justificativa |
|---|---|---|
| Unidade de previsão | **tema** = `discipline_canon/topic` (taxonomia v5) | Disciplina é trivial (0,97); tema é o alvo da pesquisa |
| Folds | X = 2017…2025, treino ≤ X, teste X+1 (9 folds) | Janela expansiva, igual ao backtest_temas atual |
| K | Fixo por fold = nº de temas distintos da edição X+1 | Temas reais variam por edição; K fixo dentro do fold mantém comparabilidade entre métodos |
| Métricas | Precision@K, Recall@K, F1@K, NDCG@K, MAP@K | Cobertura de ranqueamento e de conjunto |
| Piso | Aleatório: sorteia K temas do universo de temas até X (média de N execuções) | Escala inferior |
| Teto | Oráculo: prevê exatamente os K temas de X+1 que caíram | Escala superior; satura em 1,00 |
| IC | Bootstrap (≥ 1.000 reamostragens) sobre os 9 folds, IC 95% | 9 folds = amostra pequena; IC é obrigatório |
| O que sai | `backtest_tfidf.py` removido; o 0,90 marcado como inválido no histórico | É classificador, não previsor (lê a prova X+1) |

---

## Plano de execução

| Fase | O que resolve | Tarefas |
|---|---|---|
| A — Limpeza | Tirar o vazamento da comparação | M3.1 |
| B — Protocolo | Regras fixas escritas e aprovadas | M3.2 |
| C — Execução unificada | Um script, 4 baselines + piso + teto | M3.3, M3.4 |
| D — Inferência | IC 95% e teste vs. melhor baseline | M3.5 |
| E — Relatórios | Por fold e comparativo final | M3.6 |

---

## Tasks

### Fase A — Limpeza do vazamento (½ sessão)

- [x] **A1 (M3.1)** 📏 Remover `evaluation/backtest_tfidf.py` (e `data/resultados/backtest_tfidf.json`); marcar o 0,90 como **inválido** nos relatórios existentes; atualizar `docs/MAPA-DO-PROJETO.md` §4 (a "leitura honesta") ✅ 29/10/2026
  - *Aceite:* **PASS** — script e JSON apagados; gráfico regenerado sem o TF-IDF (`evaluation/grafico.py`); README, dashboard e MAPA §4 marcam o 0,90 como inválido (vazamento) e fora de qualquer comparação

### Fase B — Protocolo (½ sessão)

- [x] **B1 (M3.2)** 📏 Escrever `docs/referencia/protocolo-avaliacao.md`: unidade = tema (v5), folds, K, métricas com definições, piso/teto, IC, regras de comparação (diferença vs. melhor baseline) ✅ 29/10/2026
  - *Aceite:* **PASS** — protocolo v1 escrito e aprovado (unidade tema v5, folds 2017–2025, K = temas da edição de teste, 5 métricas, piso aleatório 1.000 execuções, teto oráculo, IC bootstrap ≥ 1.000, regras de declaração de superioridade, limitações obrigatórias)

### Fase C — Execução unificada (1 sessão)

- [ ] **C1 (M3.3)** 🔧 Unificar em `evaluation/run.py --metodo <nome>`: mesmas funções de folds e métricas para frequência, recência, Markov e recência_ponderada, rodando **por tema**
  - *Aceite:* um script; saída única em `data/resultados/`
- [ ] **C2 (M3.4)** 📏 Adicionar **aleatório** (piso, média de N execuções com seed fixa) e **oráculo** (teto) à mesma tabela
  - *Aceite:* tabela com aleatório ≤ baselines ≤ oráculo

### Fase D — Inferência e relatórios (½ sessão)

- [x] **D1 (M3.5)** 📏 Intervalo de confiança (bootstrap sobre os folds) e teste de diferença vs. o melhor baseline ✅ 29/10/2026
  - *Aceite:* **PASS** — `evaluation/run.py` computa IC 95% por bootstrap (2.000 reamostragens sobre os folds) para todo método × métrica (`data/resultados/ics_m3.json`); teste pareado vs. o melhor baseline (recência) implementado — nenhuma diferença entre baselines é significativa (9 folds)
- [x] **D2 (M3.6)** 📝 Relatório por fold: temas previstos × temas que caíram ✅ 29/10/2026
  - *Aceite:* **PASS** — `data/resultados/relatorio_folds.md` (por fold: caíram / acertos por método / temas que caíram e não foram previstos) e `comparacao_m3.md` (tabela com IC + teste pareado + sensibilidade P@10/P@20 + leitura honesta)
- [x] **D3** 📝 Atualizar `docs/MAPA-DO-PROJETO.md` §4 com os números novos (por tema, com IC) e a leitura honesta ✅ 29/10/2026
  - *Aceite:* **PASS** — §4 atualizado: números oficiais do M3 por tema (0,90–0,91, saturado no K = temas da edição), sensibilidade P@10/P@20 (baselines pior que o aleatório no topo do ranqueamento), TF-IDF inválido, consequência para o M4

---

## Dependências e ordem

- A (limpeza) → B (protocolo) → C (execução) → D (inferência e relatórios).
- O M4 (modelos) só começa depois de B1 aprovado (o protocolo é o contrato do M4).

**Total: ~2 sessões** (estimativa do roadmap: 2).

## Riscos

- 9 folds = amostra pequena → ICs largos; diferenças pequenas entre métodos não serão significativas — relatar por disciplina/era conforme o plano
- O baseline Markov por tema (0,79 no relatório antigo) pode subir/descer com a taxonomia v5 — os números oficiais do M3 substituem os antigos
- Temas raros demais podem never appear nos folds de treino → poucos temas "não vistos"; o piso aleatório usa o universo de temas por fold, mitigando
