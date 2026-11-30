# Relatório final — CACD Forecast AI (v1.0)

> Marco M6.1 · 30/11/2026 · dados do repo `padrao-embaixador` (taxonomia v6, protocolo v1).
> Regra do projeto: toda métrica publicada vem com a frase do que ela **não** prova.

---

## 1. Pergunta de pesquisa

**Treinando só com as provas do CACD até o ano X, um modelo consegue prever quais *temas*
cairão em X+1 melhor do que um chute estatístico simples?**

- Objeto: a distribuição temática da 1ª fase (8 disciplinas, 40 temas), **não** a questão literal.
- Critério de sucesso definido a priori: superar os baselines (frequência, recência,
  recência ponderada, Markov) em **Precision@K por tema**, com K = nº de temas da edição de
  teste, em backtesting temporal sem vazamento, com IC 95%.

## 2. Dados

- **23 edições (2003–2026)**, 463 PDFs catalogados com URL de origem e SHA-256
  (`verify_manifest.py`: 463 conferidos, 0 divergências).
- **1ª fase: 5.293 itens**, 97,4% com gabarito oficial, 100% de proveniência rastreável
  (`source_type`/`source_file`), 100% `manual` (transcrição revisada).
- **Taxonomia v6**: 40 temas em 8 disciplinas, atribuição por regras fixas a priori
  (keyword no item; fallback por disciplina), **sem vazamento temporal** — a classificação
  de um item depende só do próprio texto. Validada por revisão manual em 3 iterações
  (amostra de 50 itens, seed fixa 2028): 68% → 76% → 88% → **100% de concordância**.
- Cobertura detalhada e defeitos conhecidos: [`data/README.md`](data/README.md).

## 3. Método

Protocolo único (v1, `docs/referencia/protocolo-avaliacao.md`), implementado uma única vez
(`evaluation/run.py`) — nenhum método traz código de avaliação próprio:

- **Folds**: X = 2017…2025 (treino ≤ X, teste X+1) — 9 folds, janela expansiva.
- **Formulação**: para cada (tema, ano), prever P(tema cai em X+1) a partir do histórico ≤ X;
  ranquear por probabilidade; cortar no K da edição.
- **Métodos**: 4 baselines estatísticos + aleatório (piso, 1.000 execuções) + oráculo (teto)
  + 2 modelos (regressão logística padronizada, HistGradientBoosting) com 11 features de
  histórico ≤ X (frequência acumulada, recência, streak, tendência, nº de itens, era da banca,
  disciplina).
- **Incerteza**: IC 95% por bootstrap (2.000 reamostragens sobre os folds); comparação pareada
  contra o melhor baseline.
- **Calibração**: Brier, ECE e curva de confiabilidade; versão isotônica (M4.5).
- **Anti-vazamento**: testes automatizados (taxonomia e features — 19 testes no total, CI).

## 4. Resultados (9 folds, taxonomia v6)

| Método | Precision@K [IC95] | NDCG@K | MAP@K | P@10 |
|---|---|---:|---:|---:|
| `aleatório` (piso) | 0,9255 [0,905; 0,949] | 0,926 | 0,864 | **0,902** |
| `frequência` | 0,9346 [0,906; 0,961] | 0,946 | 0,906 | 0,878 |
| `recência` | 0,9374 [0,910; 0,964] | 0,936 | 0,884 | 0,867 |
| `recência_ponderada` | 0,9346 [0,907; 0,959] | 0,949 | 0,913 | 0,867 |
| `markov` (melhor baseline) | **0,9375** [0,910; 0,964] | 0,940 | 0,889 | 0,867 |
| `logreg` | 0,9088 [0,881; 0,934] | **0,953** | **0,918** | 0,878 |
| `hgb` | 0,9088 [0,881; 0,936] | 0,950 | 0,917 | 0,878 |
| `oráculo` (teto) | 1,0000 | 1,000 | 1,000 | 0,889* |

Fonte completa: [`data/resultados/comparacao_final.md`](data/resultados/comparacao_final.md).

**O que cada número não prova**:

- P@K ≈ 0,93 para todo mundo: **não prova capacidade preditiva** — ~37 dos 40 temas caem em
  toda edição; prever os 3–5 ausentes é a tarefa real, e o aleatório já acerta 89% nesse K.
- NDCG/MAP dos modelos > baselines: **não prova vantagem no corte** — indica ordenação
  posicional melhor, mas a diferença não é significativa com 9 folds (ICs largos).
- P@10 < 1,00 até para o oráculo: **não é erro de modelo** — os temas de 2026 estão parciais
  no corpus (fold 2025→2026).
- Calibração: Brier 0,161–0,169 **acima** do no-skill (0,158) → **as probabilidades não têm
  sinal preditivo real**; servem para ranquear, não para apostar valor calibrado.

### Por tema (onde os modelos diferem do Markov)

- **Modelo ganha**: segurança internacional (+0,50 de recall de tema), reescrita (+0,33),
  república velha, política externa brasileira.
- **Modelo perde**: guerra fria de Política Internacional (0,00 vs 0,80 — tema intermitente
  que o Markov replica por estar na edição anterior), meio ambiente (PI e Geografia),
  agricultura.

## 5. Limitações

1. **9 folds** — ICs largos; nenhuma diferença entre métodos é estatisticamente significativa.
2. **Tarefa saturada** — com ~92% dos pares (tema, ano) = "caiu", qualquer ranking razoável
   fica perto do teto; o espaço para "prever" é os 3–5 temas ausentes.
3. **Eras de banca distintas** (CESPE/IADES/Cebraspe) mudam formato e estilo do enunciado;
   a feature de era tenta capturar isso, mas a heterogeneidade permanece.
4. **Taxonomia por regras fixas** — concordância 100% na amostra de 50 (seed 2028), mas é
   uma classificação de granularidade única; itens de direito civil ficam em `constitucional`
   (residual, lacuna aceita).
5. **2026 parcial** no corpus no fechamento da v1.0.
6. **2003 registrada com `year=2004`** (TPS aplicado em out/2003); 2021 não está no dataset.

## 6. Resposta

**Não.** No protocolo definido a priori — backtesting temporal sem vazamento, K = temas da
edição, IC 95% — **nenhum modelo superou o melhor baseline estatístico (Markov)**. Os modelos
de ML ficaram estatisticamente indistinguíveis dos baselines (e levemente abaixo no P@K),
e suas probabilidades não foram melhor que a taxa base (Brier). O resultado é consistente com
a estrutura do problema: a prova repõe ~93% dos temas a cada edição, e o que sobra de
variação anual não se deixa prever com features de histórico simples.

**O que o projeto entrega** (e permanece de pé independentemente da resposta):

- O **dataset aberto e rastreável** das provas objetivas do CACD 2003–2026 (5.293 itens,
  proveniência total, taxonomia validada, gabarito documentado);
- O **protocolo de avaliação sem vazamento** reprodutível com um comando
  (`python -m pipeline.run`) e testado em CI;
- A **medição honesta** do teto preditivo deste tipo de feature — útil como piso para
  qualquer trabalho futuro (embeddings semânticos, features de edital, LLMs) que queira
  superar o Markov.

Trabalho futuro (fora da v1.0): embeddings semânticos dos enunciados (M4.4 opcional), dados
administrativos por edição (regime de banca), completar 2026 e as discursivas.

---

*Gerado em 30/11/2026 · repo `padrao-embaixador` · código MIT, dados CC BY 4.0.*
