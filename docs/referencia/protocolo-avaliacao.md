# Protocolo de Avaliação — Backtesting Temporal por Tema

> **Contrato de avaliação do CACD Forecast AI.** Todos os métodos — os 4 baselines
> do M3 e quaisquer modelos do M4 — são avaliados por este protocolo, sem exceção.
> Versão 1 · 29/10/2026 · aprovado antes do M4.
> Autoridade: [`../MAPA-DO-PROJETO.md`](../MAPA-DO-PROJETO.md) · plano: [`../plano-m3.md`](../plano-m3.md)

---

## 1. Pergunta de avaliação

> Treinando apenas com informações de provas até o ano X, o método prevê melhor que um
> baseline estatístico simples quais **temas** vão cair na prova X+1?

Resposta dada por Precision@K e métricas associadas, com intervalo de confiança.
Um resultado negativo ("não supera o baseline") também responde a pergunta.

---

## 2. Unidade de previsão e universo de temas

- **Unidade:** o **tema** = par `discipline_canon/topic` (ex.: `História do Brasil/era_vargas`), na taxonomia **v5** ou posterior (`data/metadata/taxonomia.yaml`). A taxonomia é congelada antes de qualquer backtest; mudá-la invalida os resultados anteriores.
- **Universo de temas de um fold:** todos os temas distintos observados em provas **de 2006 até X** (inclusive). Não há tema "não visto": o ranking cobre sempre o universo inteiro disponível no treino.
- **"Cair" na prova X+1:** um tema caiu se **pelo menos 1 item** da prova X+1 tiver esse tema.
- Itens sem `discipline_canon` ou com `topic` nulo ficam fora da avaliação.

---

## 3. Folds (temporal, janela expansiva)

| Fold X | Treino | Teste |
|---|---|---|
| 2017 | ≤ 2017 | 2018 |
| 2018 | ≤ 2018 | 2019 |
| … | … | … |
| 2025 | ≤ 2025 | 2026 |

- **9 folds.** O treino usa somente registros com `year ≤ X` (janela expansiva).
- **Vazamento (proibição):** nenhum método pode ler itens, textos, gabaritos ou estatísticas da prova X+1 ou posteriores. O TF-IDF global (que rotulava a prova de teste) foi **removido por essa razão** (M3.1); um classificador de tema não é previsor.

---

## 4. K (corte do ranking)

- **K do fold = número de temas distintos da edição de teste X+1.**
- Todo método devolve um **ranking completo** de temas (do mais provável ao menos provável); K só corta o ranking na hora de calcular as métricas.
- K é igual para **todos os métodos dentro de um fold** (comparabilidade).

---

## 5. Métricas (definições)

Com `P` = conjunto de K temas previstos (ordenados), `A` = conjunto de temas que caíram em X+1:

| Métrica | Definição |
|---|---|
| Precision@K | \|P ∩ A\| / K |
| Recall@K | \|P ∩ A\| / \|A\| |
| F1@K | média harmônica de Precision@K e Recall@K |
| NDCG@K | ganho binário descontado por posição (log₂), normalizado pelo ideal |
| MAP@K | precisão média nos acertos ao longo do ranking |

---

## 6. Métodos avaliados

### 6.1 Baselines estatísticos (o piso comparável)

Todos recebem `{ano: lista de temas que caíram}` para anos ≤ X e devolvem um ranking de temas:

1. **Frequência** — temas ordenados por frequência acumulada no treino.
2. **Recência** — temas da edição X (mais recente), na ordem em que apareceram.
3. **Markov** — temas da edição anterior estimados por transições observadas (implementação atual: temas da edição X−1).
4. **Recência ponderada** — temas ponderados por decaimento exponencial da antiguidade.

### 6.2 Piso — aleatório

Sorteia K temas do universo do fold (uniforme). Roda **N = 1.000 vezes com seeds fixas**; as métricas reportadas são as médias (o piso tem variância própria e entra no IC).

### 6.3 Teto — oráculo

Prevê exatamente os K temas de maior prioridade em A (o conjunto real). Serve apenas de escala: satura em 1,00 por definição.

### 6.4 Modelos (M4)

Qualquer modelo do M4 deve (a) receber só o histórico ≤ X, (b) devolver um ranking de temas, (c) rodar no `evaluation/run.py` sem código de avaliação próprio, (d) reportar as mesmas métricas com os mesmos ICs.

---

## 7. Inferência estatística

- **IC 95% por bootstrap** (≥ 1.000 reamostragens com reposição sobre os 9 folds) para cada método × métrica. Com 9 folds, os ICs serão largos — isso é um achado, não um defeito.
- **Teste de diferença vs. o melhor baseline:** bootstrap pareado por fold (mesmas reamostragens para os dois métodos comparados); reporta-se a diferença de Precision@K com IC 95% e a fração de reamostragens em que o modelo supera o baseline.
- Regra de linguagem: só se declara **superior** um método cujo IC da diferença exclua 0.

---

## 8. Saídas oficiais

| Arquivo | Conteúdo |
|---|---|
| `data/resultados/resultados_m3.json` | registros por fold × método × métrica |
| `data/resultados/comparacao_m3.md` | tabela final: aleatório ≤ baselines ≤ oráculo, com IC 95% |
| `data/resultados/relatorio_folds.md` | por fold: temas previstos × temas que caíram (por método) |
| `docs/assets/precision_at_k.png` | gráfico por fold |

O histórico (0,97 por disciplina; 0,79 Markov por tema; 0,90 TF-IDF **inválido — removido, M3.1**) fica registrado em [`../MAPA-DO-PROJETO.md`](../MAPA-DO-PROJETO.md) §4 e não entra em comparação.

---

## 9. Limitações conhecidas (obrigatórias em qualquer relatório)

1. **9 folds** — ICs largos; diferenças pequenas não são significativas.
2. **Unidade = tema** — a granularidade da taxonomia v5 condiciona o resultado; concordância da taxonomia ~85% (limitação documentada no M2.5, revalidação pendente).
3. **Temas raros** podem não aparecer nos folds de treino — o piso e os baselines só preveem temas do universo do treino.
4. **Eras de banca** (CESPE → IADES → Cebraspe) mudam o estilo; relatar também por era quando a diferença de regime puder explicar resultados.
