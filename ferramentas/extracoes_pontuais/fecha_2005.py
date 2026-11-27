"""Fecha o CACD_2005: importa 15 itens de 1a fase que ficaram fora do parquet
e remove as 47 linhas-fantasma de "2a fase" (questoes-pai da 1a fase rotuladas
errado na extracao automatica do archive — mesmo defeito do CACD_2003).

Fontes dos itens faltantes (ja transcritos no repo):
  - archive/questoes_faltantes.jsonl  (q11-5, q16-5, q17-1..3)
  - cursocacd/prova 2005.json         (q39-1..4, q45, q46-1..4, q49)
q42/q47 do cursocacd sao variantes MC que o parquet curado ja cobre como
itens C/E — nao importadas para nao duplicar representacao.

Nao roda import_manual completo: o parquet commitado tem correcoes posteriores
aos JSONLs (canon/topic M2, respostas) que o reimport regressaria.

Uso: python ferramentas/extracoes_pontuais/fecha_2005.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parser.document_loader import source_type_for  # noqa: E402
from parser.models import question_id  # noqa: E402

PARQUET = ROOT / "data" / "processed" / "questions.parquet"
OUT_JSONL = (
    ROOT / "data" / "raw" / "CACD_2005" / "archive" / "faltantes_1f_importados.jsonl"
)
PHANTOM_SOURCE = "data/raw/CACD_2005/archive/CESPE-2005-IRBR-Diplomata.pdf"

CANON = {
    "História": "História Mundial",
    "Português": "Língua Portuguesa",
    "Geografia": "Geografia",
}

# (arquivo, indice do objeto) -> disciplina limpa do parquet
PICKS = {
    ("archive/questoes_faltantes.jsonl", None): None,  # resolvido por (qn, itn)
    ("cursocacd/prova 2005.json", None): None,
}
WANT = {
    (11, 5): "História",
    (16, 5): "História",
    (17, 1): "História",
    (17, 2): "História",
    (17, 3): "História",
    (39, 1): "Português",
    (39, 2): "Português",
    (39, 3): "Português",
    (39, 4): "Português",
    (45, None): "Geografia",
    (46, 1): "Português",
    (46, 2): "Português",
    (46, 3): "Português",
    (46, 4): "Português",
    (49, None): "História",
}


def objs(p: Path) -> list[dict]:
    txt = p.read_text(encoding="utf-8", errors="replace")
    dec, i, out = json.JSONDecoder(), 0, []
    while i < len(txt):
        while i < len(txt) and txt[i] in " \r\n\t":
            i += 1
        if i >= len(txt):
            break
        o, j = dec.raw_decode(txt, i)
        out.append(o)
        i = j
    return out


def main() -> None:
    raw5 = ROOT / "data" / "raw" / "CACD_2005"
    picked: list[dict] = []
    for rel in ("archive/questoes_faltantes.jsonl", "cursocacd/prova 2005.json"):
        for o in objs(raw5 / rel):
            qn, itn = o.get("question_number"), o.get("item_number")
            k = (int(qn), None if itn is None else int(itn))
            if k in WANT:
                o["_disc"] = WANT[k]
                o["_src_rel"] = rel
                picked.append(o)
    assert len(picked) == len(WANT) == 15, f"esperava 15, achei {len(picked)}"

    qs = []
    for o in picked:
        disc = o["_disc"]
        src = str(o.get("source_file") or "")
        if not src.startswith("data/raw/"):
            sf = Path(src).name
            src = next(
                str(p.relative_to(ROOT)).replace("\\", "/") for p in raw5.rglob(sf)
            )
        qs.append(
            {
                # IDs existentes de 2005 foram hashados sem disciplina (antes
                # da auditoria M2); mesma convencao — so precisa ser unico
                "question_id": question_id(
                    "CACD_2005",
                    "primeira_fase",
                    None,
                    o["question_number"],
                    o["item_number"],
                ),
                "parent_question_id": None,
                "contest_id": "CACD_2005",
                "year": int(o.get("year") or 2005),
                "phase": 1,
                "stage": "primeira_fase",
                "discipline": disc,
                "question_number": o["question_number"],
                "item_number": o["item_number"],
                "question_type": "multiple_choice"
                if o.get("question_type") == "multipla_escolha"
                else str(o.get("question_type")),
                "question_text": o.get("question_text"),
                "item_text": o.get("item_text"),
                "alternatives": " | ".join(
                    f"{a['letter']}) {a.get('text', '')}"
                    for a in o.get("alternatives") or []
                    if isinstance(a, dict)
                )
                or None,
                "answer": o.get("answer"),
                "source_type": source_type_for(Path(src), {}),
                "source_file": src,
                "extraction_method": "manual",
                "warnings": None,
                "notes": f"importado de {o['_src_rel']} (faltava no parquet)",
                "discipline_canon": CANON[disc],
                "topic": None,
            }
        )
    ids = [q["question_id"] for q in qs]
    assert len(set(ids)) == len(ids), "question_id duplicado"

    OUT_JSONL.write_text(
        "\n".join(json.dumps(q, ensure_ascii=False) for q in qs) + "\n",
        encoding="utf-8",
    )
    print(f"jsonl: {OUT_JSONL.name} ({len(qs)} linhas)")

    df = pd.read_parquet(PARQUET)
    phantom = df[(df.contest_id == "CACD_2005") & (df.phase == 2)]
    print(f"phantoms 2a fase a remover: {len(phantom)}")
    assert len(phantom) == 47
    assert not (set(ids) & set(df.question_id)), "question_id colidindo"
    df = df[~df.index.isin(phantom.index)]
    df = pd.concat([df, pd.DataFrame(qs)], ignore_index=True)
    df.to_parquet(PARQUET, index=False)
    print(f"parquet: {len(df) - len(qs) + len(phantom)} -> {len(df)}")
    p1 = df[(df.contest_id == "CACD_2005") & (df.phase == 1)]
    print(
        f"1a fase 2005: {len(p1)} itens | com gabarito: {int(p1.answer.notna().sum())} | "
        f"canon: {int(p1.discipline_canon.notna().sum())}"
    )
    print("2a fase 2005:", len(df[(df.contest_id == "CACD_2005") & (df.phase == 2)]))


if __name__ == "__main__":
    main()
