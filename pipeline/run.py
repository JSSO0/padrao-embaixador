# -*- coding: utf-8 -*-
"""M5.4 — Um comando para tudo: `python -m pipeline.run`.

Roda a sequência reprodutível do projeto sobre o parquet já extraído:
taxonomia → backtest (baselines + modelos) → calibração → tabela final.
Gera exatamente os números de data/resultados/ (seeds fixas).

A extração dos PDFs (data/raw → questions.parquet) fica fora por design:
depende do Tesseract local e é idempotente por script individual
(ver pipeline/README.md).
"""

import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STEPS = [
    ("taxonomia", "pipeline.build_taxonomy"),
    ("backtest", "evaluation.run"),
    ("calibracao", "evaluation.calibracao"),
    ("tabela_final", "evaluation.comparacao_final"),
]


def main() -> int:
    for nome, modulo in STEPS:
        print(f"\n=== {nome} ({modulo}) ===")
        mod = __import__(modulo, fromlist=["main"])
        sys.argv = [modulo]
        mod.main()
    print("\n[ok] pipeline completo — data/resultados/ atualizado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
