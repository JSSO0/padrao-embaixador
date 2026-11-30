# Mapa do Projeto — CACD Forecast AI

> **Fonte única da verdade** para objetivo, marcos, status e ganhos.
> Os planos antigos (plano mestre, roadmap, tasks abertas, contexto das conversas) estão em
> `docs/historico/`. Se algo aqui divergir deles, vale este arquivo.
>
> Atualizado em 30/11/2026.

---

## 1. Objetivo em uma frase

**Medir se o histórico das provas do CACD (2003–2026) permite prever quais _temas_
vão cair na próxima edição — melhor do que um chute estatístico simples.**

- **Pergunta de pesquisa:** treinando só com provas até o ano X, quantos dos temas que
  caíram em X+1 o modelo teria acertado?
- **Critério de sucesso:** um modelo supera os baselines estatísticos (frequência, recência,
  Markov) em Precision@K **por tema**, em backtesting temporal, **sem usar nada da prova X+1**.
- **Não é objetivo:** prever a questão literal.

---

## 2. Marcos (substituem "Etapas 1–12", "M1–M6" e "T0xx")

| Marco | Entrega | Status | Critério de "pronto" |
|---|---|---|---|
| **M0 — Corpus** | PDFs catalogados, baixados e convertidos em texto | ✅ concluído | 463 arquivos com SHA-256 no manifest; texto extraído de todas as edições |
| **M1 — Dados confiáveis** | `questions.parquet` da 1ª fase sem lixo e com gabarito documentado | ✅ concluído (28/10/2026) | Nova amostra com ≥ 97% de fidelidade: **PASS — 98% (49/50, seed 2027)**; 0 linhas `rules` sem justificativa; 0 duplicatas (`pipeline/qa_duplicidade.py`); 0 itens sem resposta sem motivo. Único problema da amostra (2013 Q13 item 3) corrigido |
| **M2 — Temas** | Cada item com um tema, a partir de uma taxonomia versionada | ✅ concluído (30/11/2026) — taxonomia **v6** (40 temas), 0 sem tema, sem vazamento (8 testes); concordância manual **100% na amostra de 50 (seed 2028)** após 3 iterações (68% → 76% → 88% → 100%) | 0 itens sem tema; taxonomia versionada; classificação sem vazamento; lacuna aceita: itens de direito civil ficam em `constitucional` (residual) |
| **M3 — Avaliação honesta** | Um protocolo único de backtest por tema | ✅ concluído (29/11/2026) | Baselines + aleatório + oráculo no mesmo script, com intervalo de confiança |
| **M4 — Modelos** | Regressão logística e HistGradientBoosting contra o baseline | ✅ concluído (30/11/2026) — **resultado negativo honesto**: modelos NÃO superam o Markov em P@K; ganham só em NDCG/MAP | Tabela final modelos × baselines com IC — `data/resultados/comparacao_final.md` |
| **M5 — Reprodutibilidade** | Manifest, testes, comando único, CI | ✅ concluído (30/11/2026) | Clone, rode e confira: `python -m pipeline.run` regenera `data/resultados/`; `python verify_manifest.py` (463 arquivos íntegros); **19 testes passando**; CI no GitHub Actions (badge no README) |
| **M6 — Fechamento** | Relatório final e versão `v1.0` | ✅ concluído (30/11/2026) | [`docs/relatorio-final.md`](relatorio-final.md) — pergunta respondida (não), limitações, card do dataset (`data/README.md`), tag `v1.0` |

Ordem: **M1 → M2 → M3 → M4 → M6**, com o M5 em paralelo. Discursivas, dashboard e simulados
ficam fora da v1.0.

**Tarefas, critérios de aceite e ordem das sessões: [`ROADMAP.md`](ROADMAP.md).**

---

## 3. Ganhos até agora

| Ganho | Número | Onde ver |
|---|---|---|
| Corpus | 23 edições (2003–2026), 463 arquivos rastreáveis | `data/raw/download_manifest.csv` |
| Questões da 1ª fase | **5.135 itens**, 100% `manual` (0 `rules`) | `data/processed/questions.parquet` |
| Gabarito | **97,5%** dos itens; 0 itens sem resposta sem motivo | `python pipeline/overview.py` · `docs/relatorios/overview-questoes.md` |
| Fidelidade (M1) | **98%** na amostra de 50 (49/50, seed 2027) — marco concluído | `data/processed/qa_sample/qa_validacao_manual_m1.md` |
| Disciplinas | 8 grupos canônicos, 98,6% classificados | coluna `discipline` |
| Temas | 40 temas (v6); 0 itens sem tema; concordância **100%** na amostra de 50 (seed 2028) | coluna `topic` · `docs/relatorios/distribuicao-temas.md` |
| Discursivas | 189 itens 2ª fase + 315 linhas 3ª fase | `questions.parquet` (`stage`) |
| Backtest | 9 folds × 5 métodos rodando | `evaluation/`, `data/resultados/` |

---

## 4. Leitura honesta dos resultados do backtest

| Métrica publicada | Leitura |
|---|---|
| **0,97** Precision@K por **disciplina** (Markov/recência) | Quase todas as 8 disciplinas caem em todas as provas, então acertar a lista é trivial. **Não mede capacidade preditiva.** |
| **0,90–0,91** Precision@K por **tema** (taxonomia v6, K = temas da edição) | **Números oficiais do M3** (`data/resultados/comparacao_m3.md`, com IC 95%). A tarefa real é prever os **3–5 temas ausentes**: o aleatório já acerta 89% — o método está saturado nesse K. |
| **P@10 = 0,87–0,90** (todos os métodos, aleatório 0,90 no topo) | Qualidade do **ranqueamento** (sensibilidade de K): ninguém bate o aleatório no topo — o método continua saturado. O oráculo só faz 0,889 no P@10 porque os temas de 2026 estão parciais no corpus. |
| **M4: modelos 0,9088 vs Markov 0,9375** em P@K (tabela final: `comparacao_final.md`) | **Desfecho da pesquisa: NÃO.** Logreg e HistGB não superam o melhor baseline em Precision@K (ICs sobrepostos, 9 folds). Nas métricas posicionais os modelos ganham (NDCG 0,953 vs 0,940; MAP 0,918 vs 0,889) — o ranqueamento é melhor, mas o corte no K da edição não. Nas probabilidades, Brier (0,16–0,17) fica acima do no-skill (0,158) → sem sinal preditivo real (`calibracao_m4.md`). Onde o modelo ganha tema a tema: segurança internacional e reescrita; onde perde: guerra fria e meio ambiente de Política Internacional (temas intermitentes que o Markov replica por estarem na edição anterior). |
| **0,90** Precision@K por **tema** (TF-IDF) | **INVÁLIDO — REMOVIDO (M3.1).** `backtest_tfidf.py` lia os textos da prova X+1 e rotulava a prova que já aconteceu (vazamento). O número não é previsão e não entra em nenhuma comparação. Script e resultados apagados. |

**Consequência (desfecho do M4, 30/11/2026):** com a taxonomia v6 e K = temas da edição,
os modelos (logreg, HistGB) ficam entre o aleatório e o Markov, sem superá-lo — a pergunta
central da pesquisa está respondida com honestidade: **o histórico das provas não prevê
melhor que um chute estatístico simples** neste protocolo. O ganho real e durável do projeto
é o **dataset** (5.135 itens confiáveis + taxonomia v6 validada). Última janela honesta de
valor preditivo: o topo do ranqueamento (P@10), onde ninguém — nem os modelos — bate o
aleatório; e o fold 2025→2026 usa temas de 2026 parciais (limitação documentada).

---

## 5. Glossário (nomes usados no código)

| Termo | Significado |
|---|---|
| **CACD** | Concurso de Admissão à Carreira de Diplomata |
| `contest_id` | Edição do concurso, ex.: `CACD_2017` (edição ≠ ano-calendário) |
| `stage` | Fase da prova: `primeira_fase` (objetiva), `segunda_fase` (redação/português), `terceira_fase` (discursivas por disciplina) |
| `qn` / `question_number` | Número da questão na prova |
| `itn` / `item_number` | Número do item dentro da questão (provas de certo/errado têm vários itens por questão) |
| `discipline` | Uma das 8 matérias canônicas (História do Brasil, Política Internacional…) |
| `topic` | Tema dentro da disciplina — **é isto que o projeto tenta prever** |
| `source_type` | Origem da linha: **`rules`** = extraída automaticamente por parser · **`manual`** = transcrita/revisada à mão (vence `rules` em conflito) |
| **Banca / era** | Quem aplicou a prova: CESPE antigo (2003–2016), Cebraspe (2017–18, 2024–26), IADES (2019–23). Muda o formato do PDF |
| **Fold X** | Rodada do backtest: treina com provas até X, testa em X+1 (X = 2017…2025) |
| **Precision@K** | Dos K temas que o modelo apostou, quantos realmente caíram |
| **Baseline** | Regra estatística simples (frequência, recência, recência ponderada, Markov) usada como piso |
| **Vazamento (leakage)** | Usar informação da prova X+1 para "prever" a X+1; invalida o resultado |
| **Laya / Jev** | Modelos de decisão probabilística planejados para o M4 (ainda não usados) |

---

## 6. Onde está cada coisa

| Quero… | Onde |
|---|---|
| Ver objetivo, marcos e ganhos | **este arquivo** |
| Ver o que falta até o fim | `docs/ROADMAP.md` |
| Rodar o pipeline de dados (ordem é crítica) | `pipeline/README.md` |
| Rodar o backtest | `evaluation/` → resultados em `data/resultados/` |
| Ver números por ano | `docs/relatorios/overview-questoes.md` |
| Ver o dashboard visual | `docs/dashboard.html` |
| Requisitos originais e specs técnicas | `docs/referencia/` |
| Histórico de decisões e planos antigos | `docs/historico/` |
| Scripts usados uma vez (OCR, resgates) | `ferramentas/extracoes_pontuais/` |
| Scripts de inspeção e depuração | `ferramentas/diagnostico/` |

### Equivalência com os planos antigos

| Antigo | Novo |
|---|---|
| Etapas 1, 3, 4 | M0 |
| Etapa 5, Etapa 6, roadmap "M1", T010–T015, T030–T032 | M1 |
| Etapa 7, roadmap "M1 taxonomia", T022 | M2 |
| Etapas 9 e 11, roadmap "M2/M3", T024, T026 | M3 |
| Etapas 8 e 10, T023, T025 | M4 |
| `verify_manifest.py` (roadmap "M4"), T033 | M5 |
| Etapa 12, roadmap "M6" (dashboard) | fora da v1.0 |
| Etapa 2 (dados administrativos) | backlog — só entra se o M4 precisar de "regime de banca" como feature |
| `plano-discursivas.md`, roadmap "M5", T015 | Paralelo — Discursivas |
| Posts (roadmap "M3/M4 post", T040, `conteudo/`) | fora dos marcos |
