# Plano do Marco 4 — Modelos

> Atividades necessárias para concluir o **M4** com sucesso.
> Fontes: [`MAPA-DO-PROJETO.md`](MAPA-DO-PROJETO.md) e [`ROADMAP.md`](ROADMAP.md). Elaborado em 29/10/2026.

---

## Spec (o que é "pronto")

**Objetivo:** testar se algo além de "repetir o passado" prevê melhor — a tabela final modelos × baselines, ganhe ou perca.

**Estado atual (M3):** protocolo v1 aprovado; aleatório (piso) 0,89 ≤ baselines ≤ 0,91 (K = temas da edição, saturado); **P@10/P@20: baselines pior que o aleatório** (0,82–0,86 vs 0,90) — é no topo do ranqueamento que um modelo tem espaço. 9 folds, IC 95% obrigatório.

**Formulação do modelo:** para cada par (tema t, ano de teste X+1), prever **P(t cai em X+1)** a partir do histórico ≤ X, ranquear os temas por probabilidade e avaliar no protocolo do M3 (P@K, R@K, F1, NDCG, MAP; K = temas da edição; também P@10/P@20).

**Critério de sucesso (definição de pronto):**
- 2 modelos (regressão logística + gradient boosting) rodando no protocolo do M3, sem código de avaliação próprio
- Tabela final publicada: `data/resultados/comparacao_final.md` (modelos × baselines, com IC 95%, por tema e por disciplina)
- Calibração documentada (Brier score + curva de confiabilidade)
- Interpretação: quais features importam e onde o modelo ganha/perde (seção no relatório)
- Teste de não-vazamento das features passando

**Fora de escopo:** embeddings semânticos (M4.4 — opcional, só se melhorar), Laya/Jev, LLM.

---

## Decisões de método

| Decisão | Escolha | Justificativa |
|---|---|---|
| Formatação do problema | Classificação binária por (tema, ano): label = tema caiu na edição | Padrão para ranking por probabilidade; cada tema é uma amostra |
| Desbalanceamento | ~92% dos pares (tema, ano) são "caiu" — reportar Brier/PR-AUC e calibrar; não usar oversampling (o ranking por probabilidade é invariante à reamostragem monótona) | Simplicidade e honestidade |
| Features | Só estatísticas de histórico ≤ X + atributos do tema (disciplina, era da banca de X+1) | M4.1; zero vazamento por construção |
| Modelo 1 | Regressão logística (sklearn, C=1.0) | Simples, interpretável (coeficientes = importâncias) |
| Modelo 2 | **HistGradientBoostingClassifier** (sklearn) — equivalente LightGBM/XGBoost sem dependência nova | O roadmap admite LightGBM/XGBoost; HistGB é a implementação LightGBM do sklearn (sem instalar nada) |
| Onde roda | `evaluation/run.py` — os modelos entram como métodos do protocolo | M3.3: ninguém traz código de avaliação próprio |
| Teste de não-vazamento das features | Para um item do ano Y, nenhuma feature pode usar dados de ano > X do fold | Teste pytest (padrão do teste da taxonomia) |

---

## Plano de execução

| Fase | O que resolve | Tarefas |
|---|---|---|
| A — Features | Tabela (tema, ano) sem vazamento | M4.1 |
| B — Modelos | Regressão logística + gradient boosting no protocolo M3 | M4.2, M4.3 |
| C — Calibração | Brier + curva de confiabilidade | M4.5 |
| D — Comparação e interpretação | Tabela final + feature importance | M4.6, M4.7 |

---

## Tasks

### Fase A — Features (1 sessão)

- [ ] **A1 (M4.1)** 🤖 Construtor `models/features.py`: para cada (tema t, ano alvo) com dados só ≤ X — frequência acumulada (proporção de anos com o tema desde 2006), caiu nos últimos 1/2/3 anos, anos desde a última aparição (999 se nunca), nº de itens nos últimos 1/2/3 anos, tendência (últimos 3 anos vs 3 anteriores), disciplina do tema, era da banca do ano alvo, nº de temas que caíram por era
  - *Aceite:* módulo `models/features.py` + teste de não-vazamento (as features de (t, X+1) não mudam se itens de > X forem alterados/removidos)
- [ ] **A2** 🤖 Dataset de treino por fold: para cada tema do universo ≤ X × cada ano de treino ≤ X, label = caiu; salva em `data/processed/features_m4.parquet` (reprodutível por script)

### Fase B — Modelos (1–2 sessões)

- [ ] **B1 (M4.2)** 🤖 Modelo 1: **regressão logística** (padronização + sklearn LogisticRegression), treinado por fold (expansivo: treina com anos ≤ X, prevê X+1)
  - *Aceite:* rodado no protocolo M3 (mesmo código de folds/métricas do `run.py`)
- [ ] **B2 (M4.3)** 🤖 Modelo 2: **HistGradientBoosting** (sklearn — LightGBM-like)
  - *Aceite:* rodado no protocolo M3
- [ ] **B3** 🤖 Integrar os 2 modelos como métodos do `evaluation/run.py` (ranking por probabilidade; mesma tabela, mesmas métricas, mesmo IC)
  - *Aceite:* `python evaluation/run.py` inclui `logreg` e `hgb` na tabela com aleatório ≤ baselines ≤ oráculo

### Fase C — Calibração (½ sessão)

- [ ] **C1 (M4.5)** 📏 Calibração: Brier score por modelo e curva de confiabilidade (10 bins) para o melhor modelo; se mal calibrado, aplicar CalibratedClassifierCV (isotônica) e documentar o ganho
  - *Aceite:* probabilidades calibradas ou o desvio documentado

### Fase D — Comparação e interpretação (1 sessão)

- [ ] **D1 (M4.6)** 📏 Tabela final: modelos × baselines × aleatório × oráculo, por tema e por disciplina, com IC 95% (bootstrap igual ao M3)
  - *Aceite:* `data/resultados/comparacao_final.md` publicado — **ganhe ou perca**
- [ ] **D2 (M4.7)** 📝 Interpretação: coeficientes da logística + importâncias do HGB; em quais disciplinas/eras o modelo ganha ou perde
  - *Aceite:* seção no comparacao_final.md (vai para o relatório final do M6)
- [ ] **D3** 📝 Atualizar `docs/MAPA-DO-PROJETO.md` §4 com o desfecho (o modelo supera ou não o baseline) — fecha a pergunta central da pesquisa

---

## Dependências e ordem

- A (features) → B (modelos) → C (calibração) → D (comparação/interpretação).
- O protocolo do M3 (aprovado) é o contrato; nenhum modelo traz código de avaliação próprio.

**Total: ~3–4 sessões** (estimativa do roadmap: 3–5).

## Riscos

- **~92% dos pares (tema, ano) são "caiu"** — o modelo pode colapsar para a classe majoritária; a comparação no P@10/P@20 (onde o baseline é mais frágil) e o Brier mostram se há sinal real
- **40 temas × ~20 anos = ~800 amostras de treino por fold** — HGB com early stopping; logreg com regularização
- **Nenhuma melhoria é o resultado esperado**: temas que caem ~92% das vezes são pouco previsíveis além da persistência; um resultado negativo também fecha o projeto (com honestidade)
- `sklearn` precisa entrar no `requirements.txt` (M5.2)
