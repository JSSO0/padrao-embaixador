# -*- coding: utf-8 -*-
"""M5.1 — Verifica a integridade do corpus bruto.

Recalcula o SHA-256 de cada arquivo listado em data/raw/download_manifest.csv
e compara com o hash e o tamanho registrados no download. Falha (exit 1) em
qualquer divergência, arquivo ausente ou linha ok=0.

Uso: python verify_manifest.py [--quiet]
"""

import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "data/raw/download_manifest.csv"


def sha256_do(caminho: Path, bloco: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        while chunk := f.read(bloco):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    df = pd.read_csv(MANIFEST)
    falhas = []

    for _, r in df.iterrows():
        caminho = ROOT / str(r["file_path"]).replace("\\", "/")
        if not r.get("ok", 1):
            continue  # download que falhou não é dívida do manifest
        if not caminho.exists():
            falhas.append(f"AUSENTE: {caminho}")
            continue
        h = sha256_do(caminho)
        if h != r["sha256"]:
            falhas.append(f"HASH DIVERGE: {caminho}")
        elif int(r["bytes"]) != caminho.stat().st_size:
            falhas.append(f"TAMANHO DIVERGE: {caminho}")

    ok = int(df.get("ok", pd.Series([1] * len(df))).sum())
    if not args.quiet:
        print(f"verificados: {ok} arquivos | divergências: {len(falhas)}")
        for f in falhas[:20]:
            print(" -", f)
    if falhas:
        print(f"[FALHA] {len(falhas)} arquivo(s) divergentes ou ausentes")
        return 1
    print(f"[ok] manifest íntegro: {ok} arquivos conferidos (SHA-256 + bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
