import java.nio.file.Files;
import java.nio.file.Path;
import java.io.UncheckedIOException;

/** Exercita falha real de criação do arquivo temporário, sem permissões especiais. */
public class ProbeRevisado {
    public static void main(String[] args) throws Exception {
        Path estoque = Path.of("estoque.csv");
        Files.writeString(estoque, "A;10\n");
        Path log = Path.of("pasta-inexistente", "movimentacoes.txt");
        EstoqueArquivo e = new EstoqueArquivo(estoque, log);
        String saida;
        try {
            saida = "retorno=" + e.registrarSaida("A", 2);
        } catch (UncheckedIOException ex) {
            saida = "ex=" + ex.getClass().getSimpleName();
        }
        System.out.println(saida + ";saldo=" + e.consultarQuantidade("A")
                + ";ultima=" + e.getUltimaMovimentacao()
                + ";log=" + (Files.exists(log) ? "existe" : "ausente"));
    }
}
