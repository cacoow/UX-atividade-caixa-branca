import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.LinkOption;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.NoSuchFileException;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.stream.Stream;

/** Executa o mesmo cenário contra cada versão, em processos isolados. */
public class Probe {
    // Conta apenas os descritores que referenciam o CSV da fixture.
    // Não força GC (que poderia mascarar a ausência de fechamento explícito).
    private static long leitoresAbertos(Path arquivo) throws IOException {
        Path esperado = arquivo.toRealPath();
        try (Stream<Path> fds = Files.list(Path.of("/proc/self/fd"))) {
            return fds.filter(fd -> {
                try {
                    return Files.readSymbolicLink(fd).equals(esperado);
                } catch (NoSuchFileException ex) {
                    // Um descritor pode fechar entre listagem e leitura do link.
                    return false;
                } catch (IOException ex) {
                    throw new UncheckedIOException("Falha na inspeção de descritores", ex);
                }
            }).count();
        }
    }

    public static void main(String[] args) throws Exception {
        if (args[0].equals("verificarRead")) {
            // O mesmo tipo de leitor do legado, isolado em um pré-teste.
            try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.FileReader("estoque.csv"))) {
                System.out.print("abertura=OK;");
                try {
                    r.readLine();
                    System.out.print("readLine=OK");
                } catch (IOException ex) {
                    System.out.print("readLine=IOException");
                }
            } catch (IOException ex) {
                System.out.print(";IOException ao abrir/fechar");
            }
            System.out.println();
            return;
        }
        if (args[0].equals("verificarFull")) {
            // Confirma que a falha é na escrita, não na abertura.
            try (java.io.FileWriter w = new java.io.FileWriter("movimentacoes.txt", true)) {
                System.out.print("abertura=OK;");
                try {
                    w.write("A".repeat(24000) + ";1\n");
                    System.out.print("write=OK");
                } catch (java.io.IOException ex) {
                    System.out.print("write=IOException");
                }
            } catch (java.io.IOException ex) {
                System.out.print(";IOException ao abrir/fechar");
            }
            System.out.println();
            return;
        }
        EstoqueArquivo e = new EstoqueArquivo();
        String cod = args[1].equals("@NULL") ? null :
                args[1].equals("@LONGO") ? "A".repeat(24000) : args[1];
        String resultado;
        try {
            switch (args[0]) {
                case "consulta":
                    resultado = "saldo=" + e.consultarQuantidade(cod);
                    break;
                case "saida":
                    resultado = "retorno=" + e.registrarSaida(cod, Integer.parseInt(args[2]));
                    break;
                case "sequencia":
                    boolean primeira = e.registrarSaida(cod, Integer.parseInt(args[2]));
                    EstoqueArquivo nova = new EstoqueArquivo();
                    int saldo = nova.consultarQuantidade(cod);
                    boolean segunda = nova.registrarSaida(cod, Integer.parseInt(args[3]));
                    resultado = "primeira=" + primeira + ";saldo=" + saldo + ";segunda=" + segunda;
                    break;
                case "estado":
                    boolean sucesso = e.registrarSaida(cod, 2);
                    boolean recusa = e.registrarSaida("B", 999);
                    resultado = "primeira=" + sucesso + ";segunda=" + recusa;
                    break;
                case "concorrencia":
                    EstoqueArquivo e2 = new EstoqueArquivo();
                    int quantidade = Integer.parseInt(args[2]);
                    CountDownLatch prontos = new CountDownLatch(2);
                    CountDownLatch inicio = new CountDownLatch(1);
                    ExecutorService pool = Executors.newFixedThreadPool(2);
                    try {
                        Future<Boolean> f1 = pool.submit(() -> { prontos.countDown(); inicio.await(); return e.registrarSaida(cod, quantidade); });
                        Future<Boolean> f2 = pool.submit(() -> { prontos.countDown(); inicio.await(); return e2.registrarSaida(cod, quantidade); });
                        if (!prontos.await(5, TimeUnit.SECONDS)) throw new IllegalStateException("Threads não prontas");
                        inicio.countDown();
                        boolean a1 = f1.get(5, TimeUnit.SECONDS);
                        boolean a2 = f2.get(5, TimeUnit.SECONDS);
                        boolean estadosCorretos = (a1 ? cod.equals(e.getUltimaMovimentacao()) : e.getUltimaMovimentacao().isEmpty())
                                && (a2 ? cod.equals(e2.getUltimaMovimentacao()) : e2.getUltimaMovimentacao().isEmpty());
                        resultado = "aceitas=" + ((a1 ? 1 : 0) + (a2 ? 1 : 0))
                                + ";saldo=" + new EstoqueArquivo().consultarQuantidade(cod)
                                + ";estadosCorretos=" + estadosCorretos;
                    } finally {
                        pool.shutdownNow();
                    }
                    break;
                case "fechamento":
                    Path arquivo = Path.of("estoque.csv");
                    long antes = leitoresAbertos(arquivo);
                    int quantidadeLida = e.consultarQuantidade(cod);
                    resultado = "saldo=" + quantidadeLida + ";leitoresAbertos=" + (leitoresAbertos(arquivo) - antes);
                    break;
                default:
                    throw new IllegalArgumentException("Operação desconhecida");
            }
        } catch (Exception ex) {
            resultado = "ex=" + ex.getClass().getSimpleName();
        }
        if (!args[0].equals("consulta") && !args[0].equals("fechamento")) {
            if (!args[0].equals("concorrencia")) {
                String ultima = e.getUltimaMovimentacao();
                resultado += ";ultima=" + (ultima == null ? "<null>" :
                        ultima.length() > 64 ? "<longo>" : ultima);
            }
            Path p = Path.of("movimentacoes.txt");
            if (Files.isRegularFile(p, LinkOption.NOFOLLOW_LINKS)) {
                String log = Files.readString(p).replace("\r", "").replace("\n", "|");
                resultado += ";log=" + (log.length() > 100 ? "<longo>" : log);
            } else {
                resultado += ";log=" + (Files.exists(p, LinkOption.NOFOLLOW_LINKS) ? "<especial>" : "<ausente>");
            }
        }
        System.out.println(resultado);
    }
}
