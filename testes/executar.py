#!/usr/bin/env python3
"""Compila e executa cada caso em novo diretório temporário (Python 3 + JDK 17+)."""
import argparse
import csv
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "A;10\nB;4\n"
LONGO = "A" * 24000
ARQUIVO_FALHA_LEITURA = "/proc/self/ns/mnt"
# Caso, método, caminho legado, operação, código, quantidades, estoque, diário, resultado desejado.
# None significa arquivo inexistente; @DIR / @FULL / @READERR são fixtures especiais.
CASOS = [
    ("CT01", "consultar", "C-B1", "consulta", "A", [], "", None, "ex=NoSuchElementException"),
    ("CT02", "consultar", "C-B2", "consulta", "A", [], BASE, None, "saldo=10"),
    ("CT03", "consultar", "C-B3", "consulta", "Z", [], "A;10\n", None, "ex=NoSuchElementException"),
    ("CT04", "consultar", "C-B4", "consulta", "A", [], None, None, "ex=UncheckedIOException"),
    ("CT05", "consultar", "C-B5", "consulta", "A", [], "@READERR", None, "ex=UncheckedIOException"),
    ("CT06", "consultar", "C-B6", "consulta", "A", [], ";\n", None, "ex=IllegalStateException"),
    ("CT07", "consultar", "C-B7", "consulta", "A", [], "A\n", None, "ex=IllegalStateException"),
    ("CT08", "consultar", "C-B7", "consulta", "A", [], "A;abc\n", None, "ex=IllegalStateException"),
    ("CT09", "consultar", "C-B2 (1 iteração sem match antes do match)", "consulta", "B", [], BASE, None, "saldo=4"),
    ("CT10", "consultar", "C-B2", "consulta", "A", [], "A;0\n", None, "saldo=0"),
    ("CT11", "consultar", "C-B3 (duas iterações)", "consulta", "@NULL", [], BASE, None, "ex=IllegalArgumentException"),
    ("CT12", "consultar", "C-B2", "consulta", "A", [], "A;-5\n", None, "ex=IllegalStateException"),
    ("CT13", "consultar", "C-B2", "consulta", "A", [], "A;10\nA;20\n", None, "ex=IllegalStateException"),
    ("CT14", "registrar", "R-B1 / C-B2", "saida", "A", [3], BASE, None, "retorno=true;ultima=A;log=A;3|"),
    ("CT15", "registrar", "R-B1 / C-B2", "saida", "A", [10], BASE, None, "retorno=true;ultima=A;log=A;10|"),
    ("CT16", "registrar", "R-B2 / C-B2", "saida", "A", [11], BASE, None, "retorno=false;ultima=;log=<ausente>"),
    ("CT17", "registrar", "R-B3 / C-B2", "saida", "A", [2], BASE, "@DIR", "ex=UncheckedIOException;ultima=;log=<especial>"),
    ("CT18", "registrar", "R-B4 / C-B2", "saida", "@LONGO", [1], LONGO + ";2\n", "@FULL", "ex=IllegalArgumentException;ultima=;log=<especial>"),
    ("CT19", "registrar", "R-B5 / C-B7", "saida", "A", [1], "A;abc\n", None, "ex=IllegalStateException;ultima=;log=<ausente>"),
    ("CT20", "registrar", "R-B1 / C-B2", "saida", "A", [0], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT21", "registrar", "R-B1 / C-B2", "saida", "A", [-2], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT22", "registrar", "R-B1 / C-B3 (duas iterações)", "saida", "Z", [0], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT23", "registrar", "R-B2 / C-B3 (duas iterações)", "saida", "Z", [1], BASE, None, "retorno=false;ultima=;log=<ausente>"),
    ("CT24", "registrar + consultar", "R-B1, R-B1 / C-B2 (2 saídas no legado)", "sequencia", "A", [7, 4], BASE, None, "primeira=true;saldo=3;segunda=false;ultima=A;log=A;7|"),
    ("CT25", "registrar + getter", "R-B1, R-B2 / C-B2, C-B2 (1 iteração sem match antes do match)", "estado", "A", [], BASE, None, "primeira=true;segunda=false;ultima=A;log=A;2|"),
    ("CT26", "registrar", "R-B1 / C-B3 (duas iterações)", "saida", "X;Y", [-1], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT27", "consultar", "C-B2", "consulta", "A", [], BASE, "A;3\n", "saldo=7"),
    ("CT28", "consultar", "C-B2", "consulta", "A", [], BASE, "A;11\n", "ex=IllegalStateException"),
    ("CT29", "registrar", "R-B2 / C-B4", "saida", "A", [1], None, None, "ex=UncheckedIOException;ultima=;log=<ausente>"),
    ("CT30", "consultar", "C-B7", "consulta", "A", [], "A;2147483648\n", None, "ex=IllegalStateException"),
    ("CT32", "registrar + consultar", "R-B1, R-B1 / C-B2 (2 saídas)", "sequencia", "A", [3, 4], BASE, None, "primeira=true;saldo=7;segunda=true;ultima=A;log=A;3|A;4|"),
    ("CT33", "consultar", "C-B2", "consulta", "A", [], "A;10\nB;abc\n", None, "ex=IllegalStateException"),
    ("CT34", "consultar", "C-B2", "consulta", "A", [], "A;10;extra\n", None, "ex=IllegalStateException"),
    ("CT35", "registrar", "R-B2 / C-B3 (duas iterações)", "saida", "X;Y", [1], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT36", "registrar", "R-B2 / C-B3 (duas iterações)", "saida", "", [1], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT37", "registrar", "R-B2 / C-B3 (duas iterações)", "saida", "@NULL", [1], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT38", "consultar", "C-B2", "consulta", "A", [], BASE, "Z;1\n", "ex=IllegalStateException"),
    ("CT39", "consultar", "C-B2", "consulta", "A", [], BASE, "A;0\n", "ex=IllegalStateException"),
    ("CT40", "registrar + consultar + getter", "R-B1 (2 chamadas) / C-B2", "concorrencia", "A", [7], BASE, None, "aceitas=1;saldo=3;estadosCorretos=true;log=A;7|"),
    ("CT41", "consultar", "C-B2", "fechamento", "A", [], BASE, None, "saldo=10;leitoresAbertos=0"),
    ("CT42", "registrar", "R-B1 / C-B2", "saida", "A", [2147483647], "A;2147483647\n", None, "retorno=true;ultima=A;log=A;2147483647|"),
    ("CT43", "consultar", "C-B7", "consulta", "A", [], "A;\n", None, "ex=IllegalStateException"),
    ("CT44", "registrar", "R-B2 / C-B3 (duas iterações)", "saida", "A\nB", [1], BASE, None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
    ("CT45", "registrar", "R-B2 / C-B2", "saida", "A", [1], "A;0\n", None, "retorno=false;ultima=;log=<ausente>"),
    ("CT46", "registrar", "R-B1 / C-B2", "saida", "A"*64, [1], "A"*64+";1\n", None, "retorno=true;ultima="+"A"*64+";log="+"A"*64+";1|"),
    ("CT47", "registrar", "R-B1 / C-B2", "saida", "A"*65, [1], "A"*65+";1\n", None, "ex=IllegalArgumentException;ultima=;log=<ausente>"),
]

def compilador():
    if shutil.which("javac"):
        return ["javac"]
    return ["java", "-m", "jdk.compiler/com.sun.tools.javac.Main"]

def fixture(path, valor):
    if valor is None:
        return
    if valor == "@DIR":
        path.mkdir()
    elif valor == "@FULL":
        path.symlink_to("/dev/full")
    elif valor == "@READERR":
        path.symlink_to(ARQUIVO_FALHA_LEITURA)
    else:
        path.write_text(valor, encoding="utf-8")

def leitura_falha_disponivel():
    # Pré-verifica que abrir funciona, mas uma leitura do pseudoarquivo falha.
    # Não registra nenhum conteúdo do arquivo.
    try:
        with open(ARQUIVO_FALHA_LEITURA, "rb", buffering=0) as f:
            try:
                f.read(1)
            except OSError:
                return True
    except OSError:
        pass
    return False

def descricao(valor):
    if valor is None:
        return "ausente"
    if valor == "":
        return "vazio"
    if valor == "@DIR":
        return "diretório no lugar do arquivo"
    if valor == "@FULL":
        return "link para /dev/full (Linux)"
    if valor == "@READERR":
        return "link para " + ARQUIVO_FALHA_LEITURA + " (abertura OK, leitura falha)"
    if len(valor) > 100:
        return "A repetido 24000 vezes;2"
    return valor.replace("\n", " ↵ ")

def descrever_entrada(op, cod, nums):
    c = "null" if cod == "@NULL" else "A×24000" if cod == "@LONGO" else repr(cod)
    if op == "consulta":
        return f"consultarQuantidade({c})"
    if op == "saida":
        return f"registrarSaida({c}, {nums[0]})"
    if op == "sequencia":
        return (f"registrarSaida({c}, {nums[0]}); nova instância: "
                f"consultarQuantidade({c}); registrarSaida({c}, {nums[1]})")
    if op == "estado":
        return f"registrarSaida({c}, 2); registrarSaida('B', 999); getUltimaMovimentacao()"
    if op == "concorrencia":
        return f"duas instâncias, duas threads: registrarSaida({c}, {nums[0]}); consultarQuantidade({c}); getter"
    if op == "fechamento":
        return f"consultarQuantidade({c}); contar descritores abertos de estoque.csv antes/depois"
    raise ValueError(op)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidencias", action="store_true", help="Atualiza a matriz CSV de evidência.")
    args = parser.parse_args()
    resultados = []
    readerr = leitura_falha_disponivel()
    full = pathlib.Path("/dev/full").exists()
    descritores = pathlib.Path("/proc/self/fd").is_dir()
    print(subprocess.run(["java", "-version"], capture_output=True, text=True, check=True).stderr.strip())
    print("Compilação:", " ".join(compilador()), "(original e revisado isolados)")
    print(f"Fixtures Linux: falha de read={readerr}; /dev/full={full}; descritores={descritores}")
    with tempfile.TemporaryDirectory(prefix="caixa-branca-") as tmp:
        tmp = pathlib.Path(tmp)
        for versao in ("original", "revisado"):
            build = tmp / versao
            build.mkdir()
            javafiles = [ROOT / versao / "EstoqueArquivo.java", ROOT / "testes" / "Probe.java"]
            if versao == "revisado":
                javafiles += [ROOT / "revisado" / "Principal.java", ROOT / "testes" / "ProbeRevisado.java"]
            subprocess.run(compilador() + ["-encoding", "UTF-8", "-d", str(build)] + list(map(str, javafiles)), check=True)
            print(f"\n=== {versao.upper()} ===")
            if versao == "original" and readerr:
                with tempfile.TemporaryDirectory(dir=tmp) as d_read:
                    d_read = pathlib.Path(d_read)
                    fixture(d_read / "estoque.csv", "@READERR")
                    preflight = subprocess.run(["java", "-cp", str(build), "Probe", "verificarRead", "A"], cwd=d_read, text=True, capture_output=True, timeout=15, check=True)
                    print("Pré-teste CT05 (mesmo BufferedReader/FileReader):", preflight.stdout.strip())
                    readerr = "abertura=OK;readLine=IOException" in preflight.stdout
            if versao == "original" and full:
                with tempfile.TemporaryDirectory(dir=tmp) as d_full:
                    d_full = pathlib.Path(d_full)
                    fixture(d_full / "movimentacoes.txt", "@FULL")
                    preflight = subprocess.run(["java", "-cp", str(build), "Probe", "verificarFull", "A"], cwd=d_full, text=True, capture_output=True, timeout=15, check=True)
                    print("Pré-teste CT18 (mesmo FileWriter):", preflight.stdout.strip())
                    full = "abertura=OK;write=IOException" in preflight.stdout
            for id_, metodo, caminho, op, cod, nums, estoque, log, esperado in CASOS:
                with tempfile.TemporaryDirectory(dir=tmp) as d:
                    d = pathlib.Path(d)
                    if (estoque == "@READERR" and not readerr) or (log == "@FULL" and not full) or (op == "fechamento" and not descritores):
                        observado, status = "fixture externa indisponível", "NÃO EXECUTADO"
                    else:
                        fixture(d / "estoque.csv", estoque)
                        fixture(d / "movimentacoes.txt", log)
                        cmd = ["java", "-cp", str(build), "Probe", op, cod] + list(map(str, nums))
                        result = subprocess.run(cmd, cwd=d, text=True, capture_output=True, timeout=15, check=True)
                        observado = result.stdout.strip()
                        status = "PASSOU" if observado == esperado else "FALHOU"
                    entrada = descrever_entrada(op, cod, nums)
                    pre = "estoque.csv: " + descricao(estoque) + "; movimentacoes.txt: " + descricao(log)
                    if op == "fechamento":
                        pre += "; Linux: /proc/self/fd disponível; sem GC forçado"
                    if op == "concorrencia":
                        pre += "; duas threads liberadas pela mesma barreira na mesma JVM"
                    resultados.append([id_,versao,metodo,caminho,entrada.strip(),pre,esperado,observado,status,"evidencias/execucao.txt — "+versao+"/"+id_])
                    print(f"{id_} | {status} | esperado: {esperado} | observado: {observado}")
            if versao == "revisado":
                with tempfile.TemporaryDirectory(dir=tmp) as d:
                    result = subprocess.run(["java", "-cp", str(build), "ProbeRevisado"], cwd=d, text=True, capture_output=True, timeout=15, check=True)
                    observado = result.stdout.strip()
                    esperado = "ex=UncheckedIOException;saldo=10;ultima=;log=ausente"
                    status = "PASSOU" if observado == esperado else "FALHOU"
                    resultados.append(["CT31","revisado","registrar + consultar","Não se aplica (teste específico da revisão)","registrarSaida(A,2)","estoque A;10; pasta pai do diário inexistente",esperado,observado,status,"evidencias/execucao.txt — revisado/CT31"])
                    print(f"CT31 | {status} | esperado: {esperado} | observado: {observado}")
    print("\n=== RESUMO (oráculo: comportamento desejado) ===")
    for versao in ("original", "revisado"):
        linhas = [r for r in resultados if r[1] == versao]
        print(versao + ": " + ", ".join(f"{s}={sum(r[8] == s for r in linhas)}" for s in ["PASSOU","FALHOU","NÃO EXECUTADO"]))
    if args.evidencias:
        with (ROOT / "evidencias" / "resultados.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["ID","Versão","Método","Caminhos no legado (referência)","Entrada","Pré-condição","Esperado","Observado","Situação","Evidência"])
            w.writerows(resultados)
    return 1 if any(r[8] == "FALHOU" for r in resultados if r[1] == "revisado") else 0

if __name__ == "__main__":
    raise SystemExit(main())
