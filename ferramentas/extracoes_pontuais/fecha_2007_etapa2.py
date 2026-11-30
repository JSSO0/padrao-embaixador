"""Fecha o CACD_2007: transcreve q39-65 (2a etapa do TPS) a nivel de item.

A fase 1 tinha so q1-38 (110 itens); q39-65 existiam apenas em 3 linhas-blob
de fase 2. A camada de texto do PDF cursocacd (prova_objetiva_2, Caderno
LIMA, paginas 2-10) esta limpa — nada de OCR.

Layout: 2 colunas; QUESTAO N em bloco proprio; itens C/E nas linhas com
recuo (x0 ~73.7/341.3), separados por espacamento = linha + ~1.7pt (o
pymupdf as vezes mescla os itens num bloco so, entao o corte e por gap-Y
dentro de cada segmento pagina x coluna: gap > min_gap + 1.3); opcoes
A-E inline no texto (multipla escolha, parse por letra). Textos-base
compartilhados ("Texto para as questoes de X a Y") sao duplicados em cada
questao que os cita, como no resto do dataset.

Disciplinas: a era TPS nao tem cabecalhos de secao (a auditoria 01979fd
pula o TPS) — atribuicao por conteudo, em blocos, documentada:
HB 39-43, HM 44-50, PI 51-65.

Validacao: q31-38 reconstruidas pelo mesmo codigo comparadas ao parquet
(ground truth) e contagem de itens por questao contra o cache de
gabaritos (anulados 46/1, 57/2 e 64/3 ficam sem resposta + note
"anulado" — o extract_gabaritos preenche/registra depois).

Uso: python ferramentas/extracoes_pontuais/fecha_2007_etapa2.py
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from parser.document_loader import source_type_for  # noqa: E402
from parser.models import question_id  # noqa: E402

PARQUET = ROOT / "data" / "processed" / "questions.parquet"
PDF = (
    ROOT / "data" / "raw" / "CACD_2007" / "cursocacd" / "prova_objetiva_2__28b91661.pdf"
)
SRC = "data/raw/CACD_2007/cursocacd/prova_objetiva_2__28b91661.pdf"
SKIP = re.compile(
    r"^(UnB / CESPE|Admiss[ãa]o|Teste de Pr[ée]-Sele[çc][ãa]o|Caderno |TESTE DE PR)"
)
PAGE_NO = re.compile(r"^[–—-]\s*\d+\s*[–—-]$")
RE_Q = re.compile(r"^QUEST[ÃA]O (\d{1,2})$")
LABEL = re.compile(r"^Texto para as quest[õo]es", re.I)
DISC = {
    **{q: "História do Brasil" for q in range(39, 44)},
    **{q: "História Mundial" for q in range(44, 51)},
    **{q: "Política Internacional" for q in range(51, 66)},
}


def limpa(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("–", " ").replace("—", " ")).strip()


def blocos(doc):
    bruto: dict[tuple, list] = {}
    ordem = []
    for pi in range(2, len(doc)):
        d = doc[pi].get_text("dict")
        for b in d["blocks"]:
            if b.get("type") != 0:
                continue
            lines = []
            for ln in b["lines"]:
                x0 = round(ln["bbox"][0], 1)
                y0 = round(ln["bbox"][1], 1)
                letra = None
                txt = ""
                for s in ln["spans"]:
                    if "D3" in s["font"]:
                        letra = s["text"].strip()
                    txt += s["text"]
                txt = txt.strip()
                if txt and not PAGE_NO.match(txt):
                    lines.append((x0, y0, txt, letra))
            if not lines or SKIP.match(lines[0][2]):
                continue
            col = 0 if b["bbox"][0] < 290 else 1
            bruto.setdefault((pi, col), []).append((round(b["bbox"][1], 1), lines))
            ordem.append((pi, col))
    # base_x = x0 mais comum do segmento (pagina x coluna)
    tags = []
    for seg in sorted(bruto):
        xs = [l[0] for _, lines in bruto[seg] for l in lines]
        base = min(xs)
        for y0, lines in bruto[seg]:
            lines = [
                (l[0], l[1], l[2], l[3], abs(l[0] - (base + 36.9)) < 2.5) for l in lines
            ]
            tags.append((seg[0], seg[1], y0, lines))
    tags.sort(key=lambda t: (t[0], t[1], t[2]))
    return tags


def parse(cache: dict, doc) -> dict[int, dict]:
    eh_mc = lambda qn: f"{qn}:0" in cache
    qs: dict[int, dict] = {}
    cur = None
    pend: list[str] = []
    for (
        pi,
        col,
        _,
        lines,
    ) in blocos(doc):
        if len(lines) == 1 and (m := RE_Q.fullmatch(lines[0][2])):
            cur = {
                "qn": int(m.group(1)),
                "texto": list(pend),
                "stem": [],
                "item_lines": [],
                "opts": [],
                "modo_texto": False,
            }
            qs[cur["qn"]] = cur
            pend = []
            continue
        if cur is None:
            pend.append(lines[0][2])
            continue
        if LABEL.match(lines[0][2]):
            cur["modo_texto"] = True
            pend.append(" ".join(l[2] for l in lines))
            continue
        if cur["modo_texto"]:
            pend.append(" ".join(l[2] for l in lines))
            continue
        if not eh_mc(cur["qn"]):
            n_item = sum(1 for l in lines if l[4])
            if n_item > len(lines) - n_item:
                cur["item_lines"].extend((pi, col, l[1], l[2]) for l in lines)
            else:
                texto = limpa(" ".join(l[2] for l in lines))
                if cur["item_lines"]:
                    pend.append(texto)
                else:
                    cur["stem"].append(texto)
            continue
        for _, _, txt, letra, _ in lines:
            if letra:
                corpo = txt[len(letra) :].lstrip()
                cur["opts"].append([letra, corpo])
            elif cur["opts"]:
                cur["opts"][-1][1] += " " + txt
            else:
                cur["stem"].append(txt)
    return qs


def itens_por_gap(item_lines: list) -> list[str]:
    """Split por gap-Y dentro de cada segmento (pagina x coluna)."""
    segs: dict[tuple, list] = {}
    for pi, col, y0, txt in item_lines:
        segs.setdefault((pi, col), []).append((y0, txt))
    itens = []
    for seg in segs.values():
        linhas = sorted(seg)
        unidas = []
        for y0, txt in linhas:
            if unidas and abs(y0 - unidas[-1][0]) <= 1.5:
                unidas[-1] = (y0, unidas[-1][1] + " " + txt)
            else:
                unidas.append((y0, txt))
        linhas = unidas
        gaps = [b[0] - a[0] for a, b in zip(linhas, linhas[1:])]
        thr = (min(gaps) + max(gaps)) / 2 if gaps else 0
        grupos: list[list[str]] = [[linhas[0][1]]]
        for (y0, txt), gap in zip(linhas[1:], gaps):
            if gap > thr:
                grupos.append([])
            grupos[-1].append(txt)
        itens.extend(" ".join(g) for g in grupos)
    return itens


def monta(cur: dict, ultimo_texto: list[str]) -> tuple[str, list[str]]:
    texto = [limpa(p) for p in cur["texto"] if not LABEL.match(p)]
    if (
        not texto
        and re.search(r"\btexto\b", " ".join(cur["stem"]), re.I)
        and ultimo_texto
    ):
        texto = ultimo_texto
    stem = limpa(" ".join(cur["stem"]))
    qt = "\\n".join(texto) + "\\n\\n" + stem if texto else stem
    return qt, texto


def main() -> None:
    cache = json.loads(
        (ROOT / "data" / "processed" / "gabaritos.json").read_text(encoding="utf-8")
    )["2007"]
    df = pd.read_parquet(PARQUET)
    doc = pymupdf.open(PDF)
    qs = parse(cache, doc)
    assert sorted(qs) == list(range(31, 66)), sorted(qs)

    for qn in range(31, 66):
        if f"{qn}:0" not in cache:
            qs[qn]["items"] = itens_por_gap(qs[qn]["item_lines"])

    d7 = df[(df.contest_id == "CACD_2007") & (df.stage == "primeira_fase")]
    ultimo_texto: list[str] = []
    montadas = {}
    for qn in range(31, 66):
        qt, texto = monta(qs[qn], ultimo_texto)
        if texto:
            ultimo_texto = texto
        montadas[qn] = qt

    for qn in range(31, 39):
        antigos = d7[d7.question_number == qn].sort_values("item_number")
        assert montadas[qn] == str(antigos.question_text.iloc[0]), f"q{qn} qt diverge"
        itens_parquet = [limpa(str(t)) for t in antigos.item_text]
        assert qs[qn]["items"] == itens_parquet, f"q{qn} itens divergem"
    print("q31-38 reconstruidas identicas ao parquet — parser validado")

    linhas = []
    for qn in range(39, 66):
        cur = qs[qn]
        disc = DISC[qn]
        qt = montadas[qn]
        if f"{qn}:0" in cache:
            letras = [L for L, _ in cur["opts"]]
            assert letras == list("ABCDE"), f"q{qn}: opcoes {letras}"
            alt = " | ".join(f"{L}) {limpa(b)}" for L, b in cur["opts"])
            linhas.append((disc, qn, None, "multiple_choice", qt, None, alt))
        else:
            esperado = max(
                int(k.split(":")[1]) for k in cache if k.startswith(f"{qn}:")
            )
            assert len(cur["items"]) == esperado, (
                f"q{qn}: {len(cur['items'])} itens vs gabarito {esperado}"
            )
            for i, it in enumerate(cur["items"], 1):
                linhas.append((disc, qn, i, "certo_errado", qt, it, None))

    cols = df.columns
    novas = []
    for disc, qn, itn, qtype, qt, it, alt in linhas:
        novas.append(
            {
                "question_id": question_id("CACD_2007", "primeira_fase", disc, qn, itn),
                "parent_question_id": None,
                "contest_id": "CACD_2007",
                "year": 2007,
                "phase": 1,
                "stage": "primeira_fase",
                "discipline": disc,
                "discipline_canon": None,
                "question_number": float(qn),
                "item_number": float(itn) if itn else None,
                "question_type": qtype,
                "question_text": qt,
                "item_text": it,
                "alternatives": alt,
                "answer": None,
                "source_type": source_type_for(Path(SRC), {}),
                "source_file": SRC,
                "extraction_method": "manual",
                "warnings": None,
                "notes": "transcrito do PDF cursocacd (2a etapa do TPS, q39-65)",
                "topic": None,
            }
        )
    ndf = pd.DataFrame(novas)[cols]
    assert ndf.question_id.is_unique
    assert not (set(ndf.question_id) & set(df.question_id)), "colisao de id"
    df = pd.concat([df, ndf], ignore_index=True)

    blobs = df[(df.contest_id == "CACD_2007") & (df.phase == 2)]
    assert len(blobs) == 3, f"esperava 3 blobs, achei {len(blobs)}"
    df = df[~df.index.isin(blobs.index)]
    print("3 linhas-blob da fase 2 removidas")

    df.to_parquet(PARQUET, index=False)
    chk = df[df.contest_id == "CACD_2007"]
    print("2007 agora:", chk.groupby("phase").size().to_dict(), "| total", len(chk))


if __name__ == "__main__":
    main()
