/** Exemplo de uso no terminal (executar no diretório dos arquivos CSV/TXT). */
public class Principal {
    public static void main(String[] args) {
        EstoqueArquivo estoque = new EstoqueArquivo();
        if (args.length == 2 && args[0].equals("consultar")) {
            System.out.println("Saldo: " + estoque.consultarQuantidade(args[1]));
        } else if (args.length == 3 && args[0].equals("sair")) {
            System.out.println("Saída registrada: " +
                    estoque.registrarSaida(args[1], Integer.parseInt(args[2])));
        } else {
            System.err.println("Uso: Principal consultar CODIGO | Principal sair CODIGO QUANTIDADE");
            System.exit(2);
        }
    }
}
