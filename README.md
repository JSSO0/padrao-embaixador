<p align="center">
  <img src="docs/assets/banner.svg" alt="CACD Forecast AI" width="100%">
</p>

<p align="center">
  <img alt="status" src="https://img.shields.io/badge/v1.0-conclu%C3%ADda-blue">
  <img alt="python" src="https://img.shields.io/badge/python-3.12%2B-blue">
  <img alt="CI" src="https://github.com/JSSO0/padrao-embaixador/actions/workflows/ci.yml/badge.svg">
  <img alt="licença" src="https://img.shields.io/badge/c%C3%B3digo-MIT-green">
  <img alt="dados" src="https://img.shields.io/badge/dados-CC%20BY%204.0-lightgrey">
</p>

# CACD Forecast AI

**Dá para prever os temas da próxima prova do CACD olhando só para as provas anteriores?**

**Resposta (v1.0): não** — no protocolo definido a priori, nenhum modelo superou o baseline
estatístico (Markov). O que o projeto entrega é um **dataset aberto e rastreável** das provas
objetivas de 2003–2026, um **protocolo de backtesting sem vazamento** reprodutível e a
**medição honesta** do teto preditivo. Resultado negativo também é resultado.

> **EN — TL;DR.** Can 23 editions (2003–2026) of the Brazilian diplomat entrance exam predict
> the *topics* of the next one? We build the dataset, run a leakage-free temporal backtest, and
> compare ML models against simple statistical baselines. **The answer: no** — the historical
> stability of the exam dominates; the deliverable is the validated open dataset and the
> reproducible evaluation protocol.

---

## O que é e o que não é

| É | Não é |
|---|---|
| Uma pesquisa com backtesting temporal: treina até o ano X, testa em X+1 | Adivinhação da questão literal |
| Uma comparação honesta entre baselines simples e modelos de ML | Promessa de tema garantido |
| Um dataset aberto e rastreável das provas objetivas do CACD | Material oficial do MRE, do IRBr ou das bancas |

## Situação atual (v1.0)

| | |
|---|---|
| **Dataset** | 5.293 itens da 1ª fase, 23 edições, 97,4% com gabarito oficial |
| **Qualidade** | Fidelidade 98% (M1, seed 2027); taxonomia v6 com **100% de concordância** (M2, seed 2028) |
| **Temas** | 40 temas em 8 disciplinas |
| **Melhor método** | Markov por tema: Precision@K = **0,9375** (tarefa saturada; aleatório 0,9255) |
| **Modelo que supera o baseline** | **Nenhum** — resposta da pesquisa (`docs/relatorio-final.md`) |

### Marcos

| Marco | Objetivo | Status |
|---|---|---|
| M0 — Corpus | Baixar e extrair o texto de todas as provas | ✅ |
| M1 — Dados confiáveis | Dataset da 1ª fase sem lixo e com gabarito documentado | ✅ |
| M2 — Temas | Cada item com um tema, em uma taxonomia versionada (v6) | ✅ |
| M3 — Avaliação honesta | Um protocolo único de backtest, sem vazamento | ✅ |
| M4 — Modelos | LogReg + HistGB contra os baselines | ✅ (desfecho: não superam) |
| M5 — Reprodutibilidade | Manifest, testes, comando único, CI | ✅ |
| M6 — Fechamento | Relatório final e versão `v1.0` | ✅ |

Detalhes: **[status e ganhos](docs/MAPA-DO-PROJETO.md)** · **[roadmap até o fim](docs/ROADMAP.md)**

---

## Como funciona

```
 PDFs oficiais ──► texto ──► questões + gabarito ──► tema de cada item ──► backtest por ano
   (scraper)      (parser)      (parser, pipeline)       (pipeline)          (evaluation)
```

1. **Coleta** — cada PDF é catalogado com a URL de origem e o hash SHA-256.
2. **Extração** — o texto sai do PDF (PyMuPDF; OCR com Tesseract nos escaneados) e é segmentado
   em questões e itens por um parser específico de cada banca (CESPE, IADES, Cebraspe).
3. **Gabarito** — as respostas oficiais são lidas dos gabaritos definitivos; itens anulados ficam sem resposta.
4. **Temas** — cada item recebe uma disciplina (8) e um tema (40, taxonomia v6).
5. **Backtest** — para cada ano X de 2017 a 2025, os métodos veem só as provas até X e apostam
   nos K temas de X+1. A métrica principal é **Precision@K por tema**. Resultados com IC 95%
   e a leitura do que cada número **não** prova em [`docs/relatorio-final.md`](docs/relatorio-final.md).

## Stack

| Camada | Ferramentas |
|---|---|
| Linguagem | Python 3.12+ |
| Dados | pandas, pyarrow (Parquet) |
| PDFs e OCR | PyMuPDF, Tesseract 5 + `pytesseract`, Pillow |
| Validação de esquema | pydantic, pandera |
| Gráficos | matplotlib |
| Coleta | requests |

## Estrutura

```
├── data/
│   ├── raw/                  # PDFs originais + download_manifest.csv (URL, SHA-256)
│   ├── metadata/             # catálogos de fontes
│   ├── processed/            # questions.parquet, gabaritos, amostras de QA
│   └── resultados/           # saídas do backtest
├── scraper/                  # download dos PDFs
├── parser/                   # extração de texto e parsers por banca
├── pipeline/                 # scripts de produção, em ordem (ver pipeline/README.md)
├── evaluation/               # baselines, métricas @K e backtest
├── ferramentas/
│   ├── extracoes_pontuais/   # OCR e resgates feitos uma única vez
│   └── diagnostico/          # inspeção e depuração
├── tests/                    # pytest
└── docs/
    ├── MAPA-DO-PROJETO.md    # objetivo, marcos, ganhos, glossário
    ├── ROADMAP.md            # tarefas até o fim do projeto
    ├── referencia/           # requisitos, specs técnicas, formatos dos PDFs
    ├── relatorios/           # relatórios de corpus e cobertura
    └── historico/            # planos e anotações de sessões antigas
```

## O dataset

`data/processed/questions.parquet` — uma linha por item. Card completo (colunas, cobertura por
ano, licença, defeitos conhecidos): **[data/README.md](data/README.md)**.

| Coluna | Significado |
|---|---|
| `contest_id` | Edição, ex.: `CACD_2017` |
| `stage` | `primeira_fase` (objetiva), `segunda_fase`, `terceira_fase` (discursivas) |
| `question_number` / `item_number` | Número da questão e do item dentro dela |
| `question_text` / `item_text` | Enunciado e texto do item |
| `answer` | Gabarito oficial (`C`/`E` ou letra); vazio se anulado |
| `discipline_canon` | Uma das 8 disciplinas |
| `topic` | Tema — o que o projeto tenta prever |
| `extraction_method` | `manual` (transcrito/revisado) ou `rules` (extraído automaticamente) |
| `source_type` / `source_file` | Origem do dado, rastreável ao PDF |

Mais termos no [glossário](docs/MAPA-DO-PROJETO.md#5-glossário-nomes-usados-no-código).

### Proveniência

Prioridade de fonte: **MRE/IRBr > Cebraspe > Wayback (oficial arquivado) > repositórios secundários**.

| Período | Banca | Fonte |
|---|---|---|
| 2003–2012 | CESPE | secundária |
| 2013–2016 | CESPE | oficial arquivada (Wayback) |
| 2017–2018 | Cebraspe | oficial |
| 2019–2023 | IADES | secundária |
| 2024–2026 | Cebraspe | oficial |

Os PDFs originais ficam no repositório (`data/raw/`) para que qualquer pessoa confira as fontes.

## Como rodar

```bash
pip install -r requirements.txt
pytest tests/                  # 19 testes (não-vazamento, métricas @K, taxonomia)
python verify_manifest.py      # integridade SHA-256 dos 463 PDFs

# núcleo reprodutível sobre o parquet existente (seeds fixas):
python -m pipeline.run         # taxonomia → backtest → calibração → data/resultados/

# reconstruir o dataset a partir dos PDFs (ordem obrigatória:
# veja pipeline/README.md):
python scraper/download.py
python parser/extract_text.py
python parser/build_dataset.py
```

O pipeline completo (importação manual, gabaritos, taxonomia) tem uma **ordem obrigatória**:
veja [`pipeline/README.md`](pipeline/README.md).

## Princípios

- **Sem vazamento** — nada da prova X+1 entra no treino, nas features ou na definição dos temas.
- **Baseline antes de IA** — nenhum modelo vale se não superar frequência, recência e Markov.
- **Incerteza explícita** — todo resultado vem com intervalo de confiança; nada é certeza.
- **Rastreabilidade** — cada item aponta para o PDF e a URL de origem.
- **Resultado negativo também é resultado** — se o histórico não prever, isso será publicado.

## Aviso

Projeto de **pesquisa e estudo**, sem vínculo com o Ministério das Relações Exteriores, o Instituto
Rio Branco, o Cebraspe ou o IADES. Não há garantia de acurácia.

## Licença

- **Código:** MIT — [`LICENSE`](LICENSE)
- **Dados derivados e documentação:** CC BY 4.0 — [`LICENSE-DATA.md`](LICENSE-DATA.md)
