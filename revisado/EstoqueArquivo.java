import java.io.BufferedReader;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.NoSuchElementException;
import java.util.Objects;
import java.util.regex.Pattern;

/**
 * Estoque inicial em CSV e diário de saídas, ambos UTF-8 e sem cabeçalho.
 * O saldo atual é o saldo inicial menos as saídas persistidas.
 * A sincronização protege instâncias desta classe na mesma JVM.
 */
public class EstoqueArquivo {
    private static final Object TRAVA = new Object();
    private static final Pattern CODIGO_VALIDO = Pattern.compile("[A-Za-z0-9_-]{1,64}");
    private final Path arquivoEstoque;
    private final Path arquivoMovimentacoes;
    private String ultimaMovimentacao = "";

    public EstoqueArquivo() {
        this(Path.of("estoque.csv"), Path.of("movimentacoes.txt"));
    }

    /** Permite utilizar arquivos de teste sem alterar o diretório corrente. */
    public EstoqueArquivo(Path estoque, Path movimentacoes) {
        arquivoEstoque = Objects.requireNonNull(estoque).toAbsolutePath().normalize();
        arquivoMovimentacoes = Objects.requireNonNull(movimentacoes).toAbsolutePath().normalize();
        if (arquivoEstoque.equals(arquivoMovimentacoes)) {
            throw new IllegalArgumentException("Arquivos de estoque e movimentos devem ser distintos");
        }
    }

    /**
     * Retorna o saldo real. Código inexistente não equivale a saldo zero.
     * Entrada inválida, arquivo corrompido e erro de I/O têm sinais distintos.
     */
    public int consultarQuantidade(String codigo) {
        validarCodigo(codigo);
        synchronized (TRAVA) {
            Integer saldo = carregarEstado().saldos.get(codigo);
            if (saldo == null) {
                throw new NoSuchElementException("Produto não cadastrado: " + codigo);
            }
            return saldo;
        }
    }

    /**
     * Registra uma saída positiva. Retorna false para produto inexistente
     * ou saldo insuficiente; falhas de entrada, dados ou I/O geram exceção.
     * O último movimento só é alterado após a persistência bem-sucedida.
     */
    public boolean registrarSaida(String codigo, int quantidade) {
        validarCodigo(codigo);
        if (quantidade <= 0) {
            throw new IllegalArgumentException("Quantidade deve ser positiva");
        }
        synchronized (TRAVA) {
            Estado estado = carregarEstado();
            Integer disponivel = estado.saldos.get(codigo);
            if (disponivel == null || quantidade > disponivel) {
                return false;
            }
            estado.movimentos.add(codigo + ";" + quantidade);
            persistirMovimentos(estado.movimentos);
            ultimaMovimentacao = codigo;
            return true;
        }
    }

    /** Último código movimentado com sucesso por esta instância. */
    public String getUltimaMovimentacao() {
        synchronized (TRAVA) {
            return ultimaMovimentacao;
        }
    }

    private static void validarCodigo(String codigo) {
        if (codigo == null || !CODIGO_VALIDO.matcher(codigo).matches()) {
            throw new IllegalArgumentException("Código deve ter 1 a 64 caracteres: letras, dígitos, _ ou -");
        }
    }

    private Estado carregarEstado() {
        Map<String, Integer> saldos = new HashMap<>();
        List<String> estoque = lerLinhas(arquivoEstoque, false);
        for (int i = 0; i < estoque.size(); i++) {
            Registro item = interpretar(estoque.get(i), arquivoEstoque, i + 1, false);
            if (saldos.putIfAbsent(item.codigo, item.quantidade) != null) {
                throw dadoInvalido(arquivoEstoque, i + 1, "Código duplicado");
            }
        }
        List<String> movimentos = lerLinhas(arquivoMovimentacoes, true);
        for (int i = 0; i < movimentos.size(); i++) {
            Registro item = interpretar(movimentos.get(i), arquivoMovimentacoes, i + 1, true);
            Integer saldo = saldos.get(item.codigo);
            if (saldo == null || item.quantidade > saldo) {
                throw dadoInvalido(arquivoMovimentacoes, i + 1, "Movimento sem produto ou saldo");
            }
            saldos.put(item.codigo, saldo - item.quantidade);
        }
        return new Estado(saldos, movimentos);
    }

    // Só o diário inexistente é interpretado como vazio; demais falhas são propagadas.
    private static List<String> lerLinhas(Path arquivo, boolean opcional) {
        List<String> linhas = new ArrayList<>();
        BufferedReader entrada;
        try {
            entrada = Files.newBufferedReader(arquivo, StandardCharsets.UTF_8);
        } catch (NoSuchFileException e) {
            if (opcional) {
                return linhas;
            }
            throw new UncheckedIOException("Arquivo obrigatório inexistente: " + arquivo, e);
        } catch (IOException e) {
            throw new UncheckedIOException("Falha ao abrir: " + arquivo, e);
        }
        try (BufferedReader leitor = entrada) {
            String linha;
            while ((linha = leitor.readLine()) != null) {
                linhas.add(linha);
            }
        } catch (IOException e) {
            throw new UncheckedIOException("Falha ao ler ou fechar: " + arquivo, e);
        }
        return linhas;
    }

    private static Registro interpretar(String linha, Path arquivo, int numero, boolean movimento) {
        // -1 preserva campos vazios no fim; exige exatamente duas colunas.
        String[] colunas = linha.split(";", -1);
        if (colunas.length != 2 || !CODIGO_VALIDO.matcher(colunas[0]).matches()) {
            throw dadoInvalido(arquivo, numero, "Formato ou código inválido");
        }
        int quantidade;
        try {
            quantidade = Integer.parseInt(colunas[1]);
        } catch (NumberFormatException e) {
            throw new IllegalStateException(arquivo + ":" + numero + ": quantidade inválida", e);
        }
        if (quantidade < 0 || (movimento && quantidade == 0)) {
            throw dadoInvalido(arquivo, numero, "Quantidade fora do intervalo permitido");
        }
        return new Registro(colunas[0], quantidade);
    }

    private static IllegalStateException dadoInvalido(Path arquivo, int numero, String detalhe) {
        return new IllegalStateException(arquivo + ":" + numero + ": " + detalhe);
    }

    // Substituição atômica de um único diário evita divergência entre dois arquivos.
    // Não usa fallback não atômico: se o sistema não suportar, a saída falha.
    private void persistirMovimentos(List<String> linhas) {
        Path temporario = null;
        try {
            temporario = Files.createTempFile(arquivoMovimentacoes.getParent(), ".mov-", ".tmp");
            Files.write(temporario, linhas, StandardCharsets.UTF_8);
            Files.move(temporario, arquivoMovimentacoes,
                    StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException e) {
            if (temporario != null) {
                try {
                    Files.deleteIfExists(temporario);
                } catch (IOException limpeza) {
                    e.addSuppressed(limpeza);
                }
            }
            throw new UncheckedIOException("Falha ao persistir movimentos: " + arquivoMovimentacoes, e);
        }
    }

    private static final class Estado {
        final Map<String, Integer> saldos;
        final List<String> movimentos;

        Estado(Map<String, Integer> saldos, List<String> movimentos) {
            this.saldos = saldos;
            this.movimentos = movimentos;
        }
    }

    private static final class Registro {
        final String codigo;
        final int quantidade;

        Registro(String codigo, int quantidade) {
            this.codigo = codigo;
            this.quantidade = quantidade;
        }
    }
}
