import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.LinkOption;

/** Executa o mesmo cenário contra cada versão, em processos isolados. */
public class Probe {
    public static void main(String[] args) throws Exception {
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
                default:
                    throw new IllegalArgumentException("Operação desconhecida");
            }
        } catch (Exception ex) {
            resultado = "ex=" + ex.getClass().getSimpleName();
        }
        if (!args[0].equals("consulta")) {
            String ultima = e.getUltimaMovimentacao();
            resultado += ";ultima=" + (ultima == null ? "<null>" :
                    ultima.length() > 64 ? "<longo>" : ultima);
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
