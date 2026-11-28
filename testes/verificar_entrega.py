#!/usr/bin/env python3
"""Audita os artefatos existentes; não modifica planilha, código ou evidências."""
import argparse
import collections
import csv
import hashlib
import re
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ABA = "CAIXA BRANCA (ESTÁTICO)"
ORIGINAL_SHA = "d37d00e00488ba38ee5b40ed9150fe59b8d1e62695b4a3ea50035f710ee47788"

def dados_xlsx(path):
    with ZipFile(path) as z:
        assert z.testzip() is None, "XLSX corrompido"
        w = ET.fromstring(z.read("xl/workbook.xml"))
        abas = [x.attrib["name"] for x in w.findall(f".//{NS}sheet")]
        assert abas == ["INFORMATIVO", "SISTEMA", "ACEITAÇÃO", "HEURISTICA NILSEN", ABA], abas
        ss = ET.fromstring(z.read("xl/sharedStrings.xml"))
        strings = ["".join(t.text or "" for t in x.iter(NS + "t")) for x in ss.findall(NS + "si")]
        sh = ET.fromstring(z.read("xl/worksheets/sheet5.xml"))
        cells = {}
        for c in sh.iter(NS + "c"):
            v = c.findtext(NS + "v")
            if c.get("t") == "s":
                v = strings[int(v)] if v is not None else None
            elif c.get("t") == "inlineStr":
                v = "".join(t.text or "" for t in c.iter(NS + "t"))
            cells[c.attrib["r"]] = v
        return abas, cells

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modelo", type=Path, help="Modelo oficial original, se disponível (validação exata das demais abas)")
    args = p.parse_args()

    original = (ROOT / "original/EstoqueArquivo.java").read_text(encoding="utf-8")
    assert len(original.splitlines()) == 46
    assert hashlib.sha256(original.encode("utf-8")).hexdigest() == ORIGINAL_SHA
    print("Original: 46 linhas; SHA-256 do texto LF confere com a cópia de referência.")

    plan = ROOT / "PLANO_DE_TESTE.xlsx"
    abas, cells = dados_xlsx(plan)
    assert [cells[f"{l}4"] for l in "ABCDE"] == ["ID", "ITEM", "STATUS", "ARTEFATO COM ERRO", "CORREÇÕES A SEREM REALIZADAS"]
    assert [cells[f"A{i}"] for i in range(5, 30)] == [str(i) for i in range(1, 26)]
    for i in range(5, 30):
        assert all(cells.get(f"{c}{i}") for c in "BCDE"), f"Item {i-4} incompleto"
    assert [cells[f"C{i}"] for i in range(5, 13)] == ["NÃO", "SIM", "SIM", "NÃO", "NÃO", "NÃO", "N/A", "NÃO"]
    assert not any("CalculadoraDeJuros" in str(v) for v in cells.values())
    severidades = collections.Counter()
    for i, linha in enumerate([5, *range(13,30)], 1):
        d = cells[f"D{linha}"]
        assert d.startswith(f"AE{i:02d} |")
        assert all(x in d for x in ("Categoria:", "Ocorrência:", "Severidade:", "Risco:"))
        severidade = re.search(r"Severidade: (.*?) — ", d).group(1)
        severidades[severidade] += 1
    print("Planilha: 5 abas; 8 itens oficiais + 17 complementares = 25; 18 achados completos.")
    print("Severidades:", ", ".join(f"{k}={v}" for k,v in severidades.items()))
    if args.modelo:
        abas_modelo, m = dados_xlsx(args.modelo)
        assert [m[f"B{i}"] for i in range(5,13)] == [cells[f"B{i}"] for i in range(5,13)]
        with ZipFile(args.modelo) as a, ZipFile(plan) as b:
            assert set(a.namelist()) == set(b.namelist())
            dif = [n for n in a.namelist() if a.read(n) != b.read(n)]
            assert dif == ["xl/worksheets/sheet5.xml"], dif
        print("Modelo: 8 perguntas preservadas; apenas sheet5.xml difere; 4 outras abas e demais componentes idênticos.")
    else:
        print("Comparação exata ao modelo: não solicitada (use --modelo para reproduzi-la).")

    graph = subprocess.check_output([sys.executable, str(ROOT / "diagramas/verificar_grafos.py")], text=True).strip()
    assert graph == (ROOT / "evidencias/grafos.txt").read_text(encoding="utf-8").strip()
    print("Grafos e independência: " + graph.replace("\n", " | "))

    casos = runpy.run_path(str(ROOT / "testes/executar.py"))["CASOS"]
    comuns = {c[0] for c in casos}
    assert len(comuns) == len(casos)
    csv_path = ROOT / "evidencias/resultados.csv"
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        resultados = list(csv.DictReader(f, delimiter=";"))
    por_versao = collections.defaultdict(dict)
    log = (ROOT / "evidencias/execucao.txt").read_text(encoding="utf-8")
    secoes = {"original": log.split("=== ORIGINAL ===",1)[1].split("=== REVISADO ===",1)[0],
              "revisado": log.split("=== REVISADO ===",1)[1].split("=== RESUMO",1)[0]}
    for row in resultados:
        ident, versao = row["ID"], row["Versão"]
        assert ident not in por_versao[versao]
        por_versao[versao][ident] = row
        assert all(row.get(c) for c in ["ID", "Versão", "Método", "Caminhos no legado (referência)", "Entrada", "Pré-condição", "Esperado", "Observado", "Situação", "Evidência"])
        st = row["Situação"]
        assert st in ("PASSOU", "FALHOU", "NÃO EXECUTADO")
        if st != "NÃO EXECUTADO":
            assert (st == "PASSOU") == (row["Esperado"] == row["Observado"])
        linha = f'{ident} | {st} | esperado: {row["Esperado"]} | observado: {row["Observado"]}'
        assert linha in secoes[versao], linha
    assert set(por_versao["original"]) == comuns
    assert set(por_versao["revisado"]) == comuns | {"CT31"}
    assert len(resultados) == 2 * len(comuns) + 1

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    ids = re.findall(r"^\| (CT\d+) \|", readme, flags=re.M)
    assert len(ids) == len(set(ids)) and set(ids) == comuns | {"CT31"}
    for linha in readme.splitlines():
        match = re.match(r"^\| (CT\d+) \|", linha)
        if not match:
            continue
        id_ = match.group(1)
        partes = re.split(r"(?<!\\)\|", linha)[1:-1]
        assert len(partes) == 8, (id_, len(partes))
        rev = por_versao["revisado"][id_]
        def code(s):
            return "`" + s.replace("|", r"\|") + "`"
        assert partes[4].strip() == code(rev["Esperado"]), id_
        assert partes[6].strip() == code(rev["Observado"])+" — **"+rev["Situação"]+"**", id_
        orig = por_versao["original"].get(id_)
        if orig:
            assert partes[5].strip() == code(orig["Observado"])+" — **"+orig["Situação"]+"**", id_
        else:
            assert partes[5].strip() == "Não se aplica", id_
    for dest in re.findall(r"\]\(([^)]+)\)",readme):
        if not dest.startswith(("http://","https://")):
            assert (ROOT / dest).exists(), f"Link local inválido: {dest}"
    print(f"Matriz: {len(ids)} casos únicos, {len(resultados)} registros de execução; resultados CSV, README e log coerentes.")
    for v, rows in por_versao.items():
        totals = collections.Counter(row["Situação"] for row in rows.values())
        print(f"{v}: planejados={len(rows)}, passou={totals['PASSOU']}, falhou={totals['FALHOU']}, não executado={totals['NÃO EXECUTADO']}")
    if por_versao["original"]["CT05"]["Situação"] != "NÃO EXECUTADO":
        assert "abertura=OK;readLine=IOException" in log
    if por_versao["original"]["CT18"]["Situação"] != "NÃO EXECUTADO":
        assert "abertura=OK;write=IOException" in log
    # Verify that all reference paths have at least one executed test, not necessarily pass against the business oracle.
    req = dict(zip(["C-B1","C-B2","C-B3","C-B4","C-B5","C-B6","C-B7","R-B1","R-B2","R-B3","R-B4","R-B5"],
                   ["CT01","CT02","CT03","CT04","CT05","CT06","CT07","CT14","CT16","CT17","CT18","CT19"]))
    covered = [p for p,c in req.items() if por_versao["original"][c]["Situação"] != "NÃO EXECUTADO"]
    print(f"Caminhos básicos exercitados (inferência por fixture e resultado): {len(covered)}/{len(req)}.")
    assert "~$*" in (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert not any(x.name.startswith("~$") for x in ROOT.rglob("*") if x.is_file())
    assert not any(row["Situação"]=="FALHOU" for row in por_versao["revisado"].values())
    print("Verificações do pacote: OK. Sem arquivo temporário de bloqueio do Office.")

if __name__ == "__main__":
    main()
