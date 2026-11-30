# Dataset — CACD Forecast AI

Card do dataset `data/processed/questions.parquet` (v1.0, 30/11/2026).
Código: MIT · Dados derivados e documentação: CC BY 4.0 (`LICENSE-DATA.md`).

## Identificação

| | |
|---|---|
| **Nome** | CACD Forecast AI — provas objetivas do CACD com gabarito e temas |
| **Cobertura** | 23 edições (2003–2026; 2021 não houve prova no dataset) |
| **Granularidade** | 1 linha = 1 item de questão (certo/errado) ou 1 questão (múltipla escolha) |
| **Arquivo** | Parquet, ~1,5 MB |
| **Proveniência** | 100% rastreável: `source_type` + `source_file` → `data/raw/download_manifest.csv` (URL + SHA-256) |

## Colunas

| Coluna | Tipo | Significado |
|---|---|---|
| `question_id` | str | ID estável da linha |
| `parent_question_id` | str | Questão-pai (itens de certo/errado compartilham o enunciado) |
| `contest_id` | str | Edição, ex. `CACD_2017` |
| `year` | int | Ano da prova (atenção: a TPS de 2003 está com `year=2004`) |
| `phase` / `stage` | str | Fase e estágio: `primeira_fase` (objetiva), `segunda_fase` (Português), `terceira_fase` (discursivas) |
| `discipline` / `discipline_canon` | str | Disciplina bruta e canonizada (8 grupos) |
| `question_number` / `item_number` | int | Número da questão e do item |
| `question_type` | str | `certo_errado`, `multipla_escolha`, `discursiva` |
| `question_text` / `item_text` | str | Enunciado (compartilhado) e texto do item |
| `answer` | str | Gabarito oficial (`C`/`E` ou letra); vazio se anulado ou não extraído |
| `source_type` | str | `manual` (transcrito/revisado à mão) ou `rules` (parser) |
| `source_file` | str | PDF de origem em `data/raw/` |
| `extraction_method` | str | Como o texto foi extraído |
| `warnings` / `notes` | str | Anomalias registradas (anulações, resgates) |
| `topic` | str | Tema da taxonomia v6 (40 temas × 8 disciplinas) — só 1ª fase |

## Cobertura (1ª fase)

| Ano | Itens | Com gabarito | % gabarito | Com tema |
|---|---:|---:|---:|---:|
| 2004* | 287 | 286 | 99,7% | 287 |
| 2005 | 158 | 147 | 93,0% | 158 |
| 2006 | 167 | 166 | 99,4% | 90 |
| 2007 | 176 | 173 | 98,3% | 110 |
| 2008 | 209 | 206 | 98,6% | 209 |
| 2009 | 221 | 217 | 98,2% | 221 |
| 2010 | 233 | 231 | 99,1% | 233 |
| 2011 | 182 | 179 | 98,4% | 182 |
| 2012 | 164 | 163 | 99,4% | 164 |
| 2013 | 128 | 121 | 94,5% | 128 |
| 2014 | 292 | 282 | 96,6% | 292 |
| 2015 | 292 | 285 | 97,6% | 292 |
| 2016 | 292 | 285 | 97,6% | 292 |
| 2017 | 292 | 281 | 96,2% | 292 |
| 2018 | 292 | 283 | 96,9% | 292 |
| 2019 | 292 | 285 | 97,6% | 292 |
| 2020 | 292 | 288 | 98,6% | 292 |
| 2022 | 292 | 291 | 99,7% | 292 |
| 2023 | 292 | 291 | 99,7% | 292 |
| 2024 | 260 | 243 | 93,5% | 260 |
| 2025 | 240 | 224 | 93,3% | 240 |
| 2026 | 240 | 226 | 94,2% | 240 |
| **Total** | **5.293** | **5.153** | **97,4%** | **5.150** |

\* inclui a TPS de 2003 (aplicada em out/2003, registrada com `year=2004`; o `contest_id` preserva a edição).

Fases avançadas: 2ª fase 128 linhas (2024–2026 com padrão de resposta), 3ª fase 389 linhas (sem padrão aplicado).

## Defeitos conhecidos (honestidade antes de tudo)

1. **140 itens da 1ª fase sem gabarito** — anulados oficiais + itens sem chave nos PDFs fonte (concentrados em 2005, 2013, 2024–2026); 0 itens sem resposta **sem motivo** (tudo anotado em `warnings`/`notes`).
2. **143 itens sem tema** (2006/2007, ~10% desses anos) — disciplina não canonizada; ficam fora do backtest.
3. **2006/2007 têm numeração não padrão** (TPS de 65–80 questões em 2 etapas) — mapeados manualmente, mas a granularidade das seções difere dos anos padrão.
4. **2026 parcial** — extração linear do formato novo Cebraspe; o fold 2025→2026 do backtest reflete essa cobertura.
5. **2021 ausente** — edição não presente nas fontes coletadas.
6. **Lacuna da taxonomia**: itens de direito civil (ato jurídico, domicílio) ficam em `constitucional` por falta de tema próprio (~0,02% do corpus).
7. **Provas escritas de 2010** com text layer cifrado — exigem OCR para serem recuperadas (dívida documentada em `pipeline/README.md`).

## Reprodução

```bash
pip install -r requirements.txt
python -m pipeline.run      # taxonomia → backtest → calibração → tabela final
python verify_manifest.py   # integridade SHA-256 dos 463 PDFs
pytest tests/               # 19 testes (inclui não-vazamento)
```

## Como citar

CACD Forecast AI (2026). *Provas objetivas do CACD 2003–2026 com gabarito e temas* (v1.0).
Repositório: `github.com/JSSO0/padrao-embaixador`. Dados: CC BY 4.0.
