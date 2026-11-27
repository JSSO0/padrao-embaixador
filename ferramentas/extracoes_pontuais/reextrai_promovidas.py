"""Re-extrai as linhas 'promovidas de fase 2 para 3' (2008-2011) do PDF cursocacd.

As linhas promovidas herdaram texto extraido pagina a pagina: rodape de pagina
grudado no fim e, em 2010 Direito q2, a questao cortada na borda da pagina
(os sub-itens finais so existem na extracao completa). Re-extracao raiz:
pdf_text de todas as paginas + marcadores QUESTAO (filtro RASCUNHO), rodape
removido; mantém o texto mais completo entre o antigo e o re-extraido.
Tambem define a disciplina faltante das promovidas de 2008 e remove a
duplicata archive de 2010 Direito q2.

Uso: python ferramentas/extracoes_pontuais/reextrai_promovidas.py
"""

import re
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PARQUET = ROOT / "data" / "processed" / "questions.parquet"
URL = re.compile(r"www\.pciconcursos\.com\.br|www\.cespe\.unb\.br")
RODAPE = re.compile(
    r"\s*(?:UnB/CESPE|CESPE/UnB|Instituto Rio Branco)"
    r".{0,220}?Secret[áa]rio\)\s*[–—-]\s*[0-9M]{1,2}\s*[–—-]*\s*$"
)


def pdf_text(p: Path) -> str:
    doc = pymupdf.open(p)
    return URL.sub(
        " ", " ".join(" ".join(pg.get_text("text").split()) for pg in doc)
    ).strip()


def corpos(src: Path) -> dict[int, str]:
    t = pdf_text(src)
    marks = [
        (int(m.group(1)), m.start(), m.end())
        for m in re.finditer(r"QUEST[ÃA]O\s+(\d{1,2})", t)
        if "RASCUNHO" not in t[m.end() : m.end() + 25]
    ]
    out = {}
    for i, (qn, s, e) in enumerate(marks):
        fim = marks[i + 1][1] if i + 1 < len(marks) else len(t)
        body = t[e:fim].split(" RASCUNHO")[0]
        body = re.sub(r"QUEST[ÃA]O\s+\d{1,2}\s*$", "", body)
        out[qn] = f"QUESTÃO {qn}{RODAPE.sub('', body).strip(' –-')}"
    return out


def main() -> None:
    df = pd.read_parquet(PARQUET)
    prom = df.notes.fillna("").str.contains("promovida de fase 2 para 3")

    n8 = prom & df.contest_id.eq("CACD_2008") & df.discipline.isna()
    df.loc[n8, "discipline"] = "Direito"
    print("2008 promovidas sem disciplina corrigidas:", int(n8.sum()))

    for idx, row in df[prom].iterrows():
        src = ROOT / row.source_file
        qn = int(row.question_number)
        velho = RODAPE.sub("", str(row.question_text)).strip()
        pdfs = corpos(src)
        novo = pdfs.get(qn)
        assert novo is not None, (
            f"{row.contest_id} {row.discipline} q{qn}: sem QUESTÃO {qn} em {src.name}"
        )
        assert "RASCUNHO" not in novo, f"q{qn} com rascunho: {novo[-80:]}"
        assert len(novo) >= len(velho) - 260, (
            f"q{qn} re-extraido muito menor: {len(novo)} vs {len(velho)}"
        )
        escolhido = novo
        df.at[idx, "question_text"] = escolhido
        df.at[idx, "notes"] = (
            "promovida de fase 2 para 3 (edital); texto completo re-extraido do PDF cursocacd"
        )
        print(
            f"  {row.contest_id} {str(row.discipline)[:20]} q{qn}: "
            f"{len(str(row.question_text))} -> {len(escolhido)} chars"
        )

    key = ["contest_id", "stage", "discipline", "question_number", "item_number"]
    dup = df[df.duplicated(subset=key, keep=False) & df.stage.ne("primeira_fase")]
    for _, grp in dup.groupby(key, dropna=False):
        keep = grp[grp.source_file.str.contains("cursocacd")]
        drop = grp.index.difference(keep.index)
        assert len(drop) <= len(grp) - 1, (
            f"duplicatas sem cursocacd para escolher: {grp}"
        )
        df = df[~df.index.isin(drop)]
        print(
            "duplicata archive removida:", [q[:8] for q in grp.loc[drop, "question_id"]]
        )

    df.to_parquet(PARQUET, index=False)
    chk = pd.read_parquet(PARQUET)
    prom2 = chk.notes.fillna("").str.contains("promovida")
    sem_fim = chk[prom2].question_text.apply(
        lambda t: bool(
            RODAPE.search(str(t))
            or re.search(r"QUEST[ÃA]O \d{1,2}\s*$", str(t).rstrip())
        )
    )
    print("promovidas com rodape/rascunho no fim:", int(sem_fim.sum()))


if __name__ == "__main__":
    main()
