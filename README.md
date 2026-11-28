# Teste de caixa branca e revisão de código-fonte
**Cenário 2 — Estoque por arquivo CSV | Java**

## 1. Introdução

O estudo analisa a classe legada `EstoqueArquivo`, responsável pela consulta de quantidades no arquivo `estoque.csv` e pela tentativa de registro de saídas em `movimentacoes.txt`. O objetivo é identificar defeitos de qualidade e segurança, modelar o fluxo de controle, derivar caminhos independentes e reproduzir os problemas antes de validar uma implementação revisada.

O arquivo [original/EstoqueArquivo.java](original/EstoqueArquivo.java) é a transcrição integral do código-base fornecido em imagem, mantendo as 46 linhas de código e comentários, sem introduzir correções. As duas versões têm o mesmo nome de classe e devem ser compiladas em diretórios separados. Os dados usados nos testes são fictícios.

### Estrutura

```text
atividade-caixa-branca/
├── original/                 # Código de referência
├── revisado/                 # Implementação e exemplo de uso
├── testes/                   # Executor, sondas e casos automatizados
├── diagramas/                # Grafos PNG/SVG, fontes DOT e verificador
├── evidencias/               # Log da execução, matriz CSV e contagem dos grafos
├── PLANO_DE_TESTE.xlsx        # Análise estática
└── README.md                 # Relatório técnico
```

## 2. Instruções de execução

### Requisitos
- JDK 17 ou superior (compilado e testado com OpenJDK 21).
- Python 3 para o executor de testes, sem dependências externas.
- Graphviz apenas para regenerar as imagens, não para executar os testes.
- Executar os comandos na raiz do repositório.

### Executar a versão corrigida

No Linux/macOS:
```sh
mkdir -p build/revisado demo
javac -encoding UTF-8 -d build/revisado revisado/EstoqueArquivo.java revisado/Principal.java
cd demo
printf 'A;10\nB;4\n' > estoque.csv
java -cp ../build/revisado Principal consultar A
java -cp ../build/revisado Principal sair A 7
java -cp ../build/revisado Principal consultar A
java -cp ../build/revisado Principal sair A 4
cd ..
```

No Windows (PowerShell):
```powershell
New-Item -ItemType Directory -Force build/revisado, demo | Out-Null
javac -encoding UTF-8 -d build/revisado revisado/EstoqueArquivo.java revisado/Principal.java
Set-Location demo
@('A;10','B;4') | Set-Content -Encoding ascii estoque.csv
java -cp ../build/revisado Principal consultar A
java -cp ../build/revisado Principal sair A 7
java -cp ../build/revisado Principal consultar A
java -cp ../build/revisado Principal sair A 4
Set-Location ..
```

Use uma pasta `demo` nova (sem diário prévio) para reproduzir o exemplo. Espera-se: saldo 10, registro aceito, saldo 3 e nova saída recusada. Execução conferida em [demo.txt](evidencias/demo.txt). O CSV permanece como saldo inicial; o diário é a fonte das saídas e é relido em novas instâncias. Não execute sobre arquivos reais: o exemplo grava o diário.

### Executar testes e reproduzir evidências

```sh
python3 testes/executar.py
python3 diagramas/verificar_grafos.py
```

No Windows, substitua `python3` por `py -3` se necessário. O executor cria um diretório temporário para cada teste; compila o código original e o revisado em diretórios distintos, executa a JVM e compara retorno, exceção, estado e conteúdo efetivo do arquivo com o resultado esperado. Não altera os arquivos do projeto. Quando `javac` não está disponível como executável, usa `java -m jdk.compiler/com.sun.tools.javac.Main` (requer módulo compilador).

Para atualizar os arquivos de evidência depois de uma nova rodada:
```sh
python3 testes/executar.py --evidencias | tee evidencias/execucao.txt
python3 diagramas/verificar_grafos.py | tee evidencias/grafos.txt
```

Em PowerShell, use `py -3` e `Tee-Object -FilePath evidencias/execucao.txt`. A matriz CSV é atualizada apenas com a opção `--evidencias`; caso os resultados mudem em outra plataforma, atualize também a tabela deste relatório.

O código de saída do executor é 1 se um teste executado da revisão falhar, e 0 caso contrário. As falhas esperadas do legado são mantidas como evidência, não tratados como falha da execução do programa de testes. Casos não executados são explicitamente contabilizados.

## 3. Etapa 1 — Análise estática

A revisão estática utiliza o código **original**. A [planilha PLANO_DE_TESTE.xlsx](PLANO_DE_TESTE.xlsx) é o modelo oficial fornecido na disciplina, preenchido exclusivamente na aba `CAIXA BRANCA (ESTÁTICO)` (nome exato da aba). Foram preservados os cinco cabeçalhos, as oito perguntas originais do checklist (IDs 1–8) e as quatro outras abas, inclusive seus exemplos preexistentes. O item 1 detalha AE01; os 17 itens complementares (IDs 9–25) detalham AE02–AE18. Assim, os 18 achados estão registrados com localização, descrição e evidência, categoria, severidade justificada, risco/consequência e recomendação, distribuídos nas colunas ARTEFATO COM ERRO e CORREÇÕES A SEREM REALIZADAS. A coluna STATUS responde às questões originais e indica não conformidade nos itens complementares; o azul identifica ausência de falha confirmada, e o vermelho, falha identificada. O item de aderência a uma arquitetura formal foi marcado N/A porque não foi fornecida arquitetura de referência; o problema de organização é discutido em AE02. O campo REVISOR ficou em branco para preenchimento pelo aluno, se exigido na entrega acadêmica, evitando expor dados pessoais no repositório público.

A classificação é baseada no impacto potencial: **crítica** para risco à integridade essencial do estoque ou das transações; **alta** para defeito funcional/operacional relevante; **média** para manutenção, portabilidade ou qualidade de dados; **baixa** para impacto isolado limitado. Não é um escore padronizado de vulnerabilidade.

| Achado | Local no original | Problema |
|---|---|---|
| AE01–AE02 | l. 6–10, 11–25, 28–44 | Documentação insuficiente do contrato, apesar dos nomes compreensíveis; persistência, parsing e negócio acoplados. |
| AE03–AE04 | l. 13–21 e 32–35 | Leitor e escritor não fechados; o escritor pode confirmar uma saída sem gravar seus dados. |
| AE05–AE06 | l. 22–25 e 36–40 | Capturas vazias ocultam erros; zero e false têm significados ambíguos. |
| AE07–AE08 | l. 16–18 | Acesso sem verificar colunas e conversão numérica sem tratar dados inválidos. |
| AE09–AE10 | l. 10–18 e 28–35 | Não valida código nem quantidade positiva; aceita valores inválidos e permite injeção de delimitadores no formato. |
| AE11 | l. 13–25 e 29–35 | Saldo não considera movimentações; repetição gera saídas acima do disponível. |
| AE12–AE13 | l. 17–19 e 25 | Duplicatas são aceitas; saldo negativo é retornado e ausente equivale a zero. |
| AE14 | l. 8, 34–35, 43–44 | Última movimentação pode não corresponder a gravação bem-sucedida; estado não protegido. |
| AE15 | l. 13 e 32 | Caminhos e codificação implícitos; dificulta portabilidade e testes. |
| AE16–AE18 | l. 15–19 e 29–35 | Consulta/escrita não atômicas, linhas inválidas não examinadas após o break e risco de escrita parcial. |

Exemplo da falha lógica: `registrarSaida("A", -2)` satisfaz `-2 <= disponivel` mesmo se o saldo for zero. Além disso, a chamada de consulta na linha 29 ocorre antes do try da escrita; uma exceção não verificada proveniente da consulta pode terminar `registrarSaida` sem chegar ao catch.

Atributo `ultimaMovimentacao`: inicializado como string vazia (l. 8), atualizado somente no fluxo que passou por `write` (l. 34) e exposto pelo getter (l. 43–44). O getter é trivial, sem grafo próprio, mas seu comportamento é verificado nos testes.

Segurança: não há JDBC, consulta SQL nem autenticação neste cenário. Os riscos de segurança aplicáveis são integridade, disponibilidade e conteúdo inválido do diário. A concatenação da linha 33 não é execução de comandos, mas pode alterar a estrutura do formato. Não há evidência de ataque executado; trata-se de risco de projeto. Nomes de arquivos fixos não caracterizam, sozinhos, traversal por parâmetro. A solução assume diretório de trabalho confiável.

## 4. Etapa 2 — Grafos de fluxo de controle

### Convenções

- Grafos intraprocedurais, calculados somente sobre o original. Entrada e saída sintéticas únicas em cada método; retorno normal e término excepcional sem tratamento convergem à saída sintética.
- Nós retangulares são comandos ou pequenos blocos sequenciais; losangos são decisões explícitas. Setas tracejadas vermelhas são arestas excepcionais; o contorno azul representa o bloco try. O contorno não é um nó e não cria arestas.
- As alternativas de `while` incluem tanto o retorno ao teste após uma linha sem correspondência quanto a saída por EOF. O `break` possui nó próprio e segue ao retorno, sem passar novamente pelo teste do laço. Cada `return` é representado por uma aresta para a saída.
- Cada operação de I/O que pode lançar `IOException` ao catch recebe uma aresta separada: abrir leitor, ler linha, abrir escritor e escrever. O catch vazio é representado como bloco que segue ao retorno normal.
- Além de I/O, os grafos modelam `ArrayIndexOutOfBoundsException` (AIOOBE), por acessar `colunas[0]` ou `colunas[1]`, e `NumberFormatException` (NFE), por converter o segundo campo. As alternativas AIOOBE do índice 1 e NFE compartilham a mesma aresta de C7 porque têm origem, destino e efeito de controle iguais. Em R2, as exceções não verificadas provenientes de C6/C7 encerram o método fora do try.
- Não se modelaram erros da JVM, falta de memória, `SecurityException` de políticas específicas, nem outras falhas não relevantes ao escopo. O método original não contém `switch`; portanto, a convenção de contagem de cada saída de `switch` não se aplica. Se houvesse, um nó com k saídas contribuiria k−1.
- Em R2, a chamada a `consultarQuantidade` é uma caixa de transferência: não se duplica o grafo C dentro de R. O resultado normal (inclusive zero após IOException ignorada) alimenta o teste R3; exceção não verificada segue a R10.

### Grafo C — consultarQuantidade(String codigo)

![Grafo original consultarQuantidade](diagramas/consultarQuantidade.png)

[Arquivo-fonte DOT](diagramas/consultarQuantidade.dot) • [SVG vetorial](diagramas/consultarQuantidade.svg)

Arestas numeradas implicitamente pela ordem abaixo (C1–C11 são os nós identificados no desenho):

| Aresta | Origem → destino | Condição |
|---|---|---|
| C-e01 | C1 → C2 | inicialização |
| C-e02 | C2 → C3 | entrada no try |
| C-e03 | C3 → C4 | abertura bem-sucedida |
| C-e04 | C3 → C9 | IOException na abertura |
| C-e05 | C4 → C5 | linha não nula |
| C-e06 | C4 → C10 | EOF |
| C-e07 | C4 → C9 | IOException em readLine |
| C-e08 | C5 → C6 | split concluído |
| C-e09 | C6 → C7 | código igual |
| C-e10 | C6 → C4 | código diferente |
| C-e11 | C6 → C11 | colunas[0] inexiste |
| C-e12 | C7 → C8 | conversão concluída |
| C-e13 | C7 → C11 | colunas[1] inexiste ou NFE |
| C-e14 | C8 → C10 | break |
| C-e15 | C9 → C10 | catch termina |
| C-e16 | C10 → C11 | retorno normal |

### Grafo R — registrarSaida(String codigo, int quantidade)

![Grafo original registrarSaida](diagramas/registrarSaida.png)

[Arquivo-fonte DOT](diagramas/registrarSaida.dot) • [SVG vetorial](diagramas/registrarSaida.svg)

| Aresta | Origem → destino | Condição |
|---|---|---|
| R-e01 | R1 → R2 | entrada |
| R-e02 | R2 → R3 | consulta retorna |
| R-e03 | R2 → R10 | NFE/AIOOBE propagada |
| R-e04 | R3 → R4 | quantidade ≤ disponível |
| R-e05 | R3 → R9 | quantidade > disponível |
| R-e06 | R4 → R5 | abre escritor |
| R-e07 | R4 → R8 | IOException ao abrir |
| R-e08 | R5 → R6 | write retorna normalmente |
| R-e09 | R5 → R8 | IOException em write |
| R-e10 | R6 → R7 | atualiza atributo |
| R-e11 | R7 → R10 | return true |
| R-e12 | R8 → R9 | catch termina |
| R-e13 | R9 → R10 | return false |

## 5. Complexidade ciclomática sobre o original

A fórmula é **V(G) = E − N + 2P**, com N = quantidade de nós, E = quantidade de arestas e P = quantidade de componentes conexos (1 em cada grafo).

| Método | N | E | P | Cálculo | V(G) |
|---|---:|---:|---:|---|---:|
| consultarQuantidade | 11 | 16 | 1 | 16 − 11 + 2 | **7** |
| registrarSaida | 10 | 13 | 1 | 13 − 10 + 2 | **5** |

**Checagem alternativa por decisões generalizadas.** Como cada grafo tem saída sintética única, usamos 1 + soma de (grau de saída − 1) dos nós com duas ou mais saídas. Isso evita depender do modo de desenho das regiões, incluindo possíveis cruzamentos de setas.

- C: C3 tem 2 saídas (+1); C4 tem 3 (+2); C6 tem 3 (+2); C7 tem 2 (+1). Assim, 1 + 1 + 2 + 2 + 1 = **7**. Sem exceções, seriam duas decisões binárias (while e if), V = 3. A modelagem das quatro arestas excepcionais acrescenta 4.
- R: R2, R3, R4 e R5 têm duas saídas cada (+4). Assim, 1 + 4 = **5**. Sem exceções, haveria apenas if, V = 2. As três arestas excepcionais acrescentam 3.

O script [verificar_grafos.py](diagramas/verificar_grafos.py) extrai nós/arestas dos DOT, calcula componentes e verifica os conjuntos independentes por eliminação gaussiana binária dos vetores de incidência. Resultado da execução em [grafos.txt](evidencias/grafos.txt): posto 7 e 5, respectivamente. Posto completo em GF(2) implica independência dos vetores inteiros de incidência também sobre os reais (um menor quadrado tem determinante ímpar, logo não nulo).

## 6. Caminhos básicos independentes

Um caminho básico é uma sequência da entrada à saída. Não se enumeram todas as possíveis iterações do while; a base representa zero iterações, sucesso e o retorno ao teste por uma linha sem correspondência. Em cada lista, após o primeiro caminho, cada novo caminho contém pelo menos uma aresta que não estava presente nos anteriores, o que demonstra independência por construção.

### consultarQuantidade — 7 caminhos

| ID | Sequência de nós | Condição de execução | Aresta nova em relação aos anteriores | Teste |
|---|---|---|---|---|
| C-B1 | C1 → C2 → C3 → C4 → C10 → C11 | CSV vazio; zero iterações; retorna 0. | caminho de referência | CT01 |
| C-B2 | C1 → C2 → C3 → C4 → C5 → C6 → C7 → C8 → C10 → C11 | Produto encontrado na primeira linha, saldo válido; break. | C-e09 | CT02, CT10 |
| C-B3 | C1 → C2 → C3 → C4 → C5 → C6 → C4 → C10 → C11 | Uma linha com outro código; próxima leitura chega ao EOF; retorna 0. | C-e10 | CT03 |
| C-B4 | C1 → C2 → C3 → C9 → C10 → C11 | Arquivo não existe; abertura falha; retorna 0. | C-e04 | CT04 |
| C-B5 | C1 → C2 → C3 → C4 → C9 → C10 → C11 | Abertura OK, readLine lança IOException; retorna 0. | C-e07 | CT05 (não executado) |
| C-B6 | C1 → C2 → C3 → C4 → C5 → C6 → C11 | Linha somente `;`, split produz array de tamanho 0; AIOOBE. | C-e11 | CT06 |
| C-B7 | C1 → C2 → C3 → C4 → C5 → C6 → C7 → C11 | Código coincide mas segundo campo ausente ou não numérico; AIOOBE/NFE. | C-e13 | CT07, CT08, CT30 |

CT09 representa a variante de C-B2 com uma iteração sem correspondência antes da linha correta: `C1 C2 C3 C4 C5 C6 C4 C5 C6 C7 C8 C10 C11`. Não é um oitavo caminho independente: combina arestas já presentes na base. Com várias linhas, o padrão de C6 → C4 pode repetir-se arbitrariamente.

### registrarSaida — 5 caminhos

| ID | Sequência de nós | Condição de execução | Aresta nova em relação aos anteriores | Teste |
|---|---|---|---|---|
| R-B1 | R1 → R2 → R3 → R4 → R5 → R6 → R7 → R10 | Consulta retorna 10, saída ≤ 10, escritor abre e write retorna normalmente. | referência | CT14, CT15 |
| R-B2 | R1 → R2 → R3 → R9 → R10 | Quantidade maior que disponível (ex.: 11 > 10). | R-e05 | CT16, CT23, CT29 |
| R-B3 | R1 → R2 → R3 → R4 → R8 → R9 → R10 | Quantidade aceita; arquivo de saída não pode ser aberto. | R-e07 | CT17 |
| R-B4 | R1 → R2 → R3 → R4 → R5 → R8 → R9 → R10 | Abertura bem-sucedida, escrita lança IOException. | R-e09 | CT18 |
| R-B5 | R1 → R2 → R10 | Consulta encontra dado inválido e lança exceção antes do try de escrita. | R-e03 | CT19 |

Os IDs C-Bx/R-Bx descrevem caminhos no grafo do legado; a revisão não precisa percorrer os mesmos nós. As saídas retornadas e os efeitos nos arquivos são verificados externamente. A cobertura aqui é a cobertura inferida dos caminhos a partir das fixtures, do código e das saídas observáveis, não medição por instrumentador.

### Exceções e condições difíceis de reproduzir

- C-B4: removendo o CSV do diretório isolado, a abertura falha sem precisar de permissões especiais.
- C-B5: a fixture proposta é um pseudoarquivo Linux que pode abrir e falhar ao ler; o executor faz pré-teste de disponibilidade. Neste ambiente, a pré-condição não foi atendida, então **CT05 não executado**. Uma estratégia determinística é usar uma cópia instrumentada/test double: uma factory de leitores retornaria um Reader que abre com sucesso e lança IOException na primeira leitura. O original possui new/FileReader fixo, logo exige seam em cópia de teste ou instrumentação; manter a cópia oficial intacta. Esse teste ainda não foi executado.
- R-B3: um diretório com nome `movimentacoes.txt` impede a abertura como arquivo comum. A revisão detecta esse erro durante a leitura do diário, antes de persistir.
- R-B4: no Linux, link no diretório temporário para `/dev/full`, com 24.000 caracteres para superar o buffer. O pré-teste usa o mesmo FileWriter e a mesma escrita, confirma abertura OK e IOException em write. O resultado false do original é compatível com R-B4. A revisão recusa esse código longo (máximo 64); CT31 testa separadamente falha real de persistência da revisão usando pasta pai inexistente.
- A falha de leitura/escrita por defeito físico do disco não precisa ser induzida; simuladores de Reader/Writer ou FileSystemProvider com falha permitem testes determinísticos futuros. Falhas de energia e erros no instante da substituição atômica não foram simulados.

## 7. Matriz de casos de teste e resultados

### Oráculo e metodologia

Adotou-se como oráculo o comportamento desejado de um gerenciador de estoque consistente (contrato descrito na seção 8). Por isso, um caso pode **falhar no original** apesar de reproduzir corretamente o defeito do seu caminho; não se trata de erro do executor. As exceções do original foram capturadas pela sonda externa, não escondidas pelo código testado. A ausência de falha não prova ausência de defeitos.

Cada caso inicia em diretório temporário independente. `retorno` mostra o booleano; `ultima` mostra o atributo via getter; `log` mostra o conteúdo verificado após a chamada (vazio significa arquivo criado, mas sem conteúdo; <ausente> significa inexistente; <especial> é diretório/link de teste). O símbolo `|` em valores de log indica quebra de linha e `↵` separa linhas das fixtures. `ex=` identifica a classe da exceção. Nos casos de consulta, verifica-se o valor ou exceção. A evidência integral, inclusive as pré-condições, está em [resultados.csv](evidencias/resultados.csv) e [execucao.txt](evidencias/execucao.txt), com o ID de cada teste em cada seção da saída.

| ID | Método e caminho legado | Entrada | Pré-condição | Esperado (oráculo) | Original: observado / situação | Revisado: observado / situação | Evidência |
|---|---|---|---|---|---|---|---|
| CT01 | consultar · C-B1 | consulta A | estoque.csv: vazio; movimentacoes.txt: ausente | `ex=NoSuchElementException` | `saldo=0` — **FALHOU** | `ex=NoSuchElementException` — **PASSOU** | [CT01](evidencias/execucao.txt) |
| CT02 | consultar · C-B2 | consulta A | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `saldo=10` | `saldo=10` — **PASSOU** | `saldo=10` — **PASSOU** | [CT02](evidencias/execucao.txt) |
| CT03 | consultar · C-B3 | consulta Z | estoque.csv: A;10 ↵ ; movimentacoes.txt: ausente | `ex=NoSuchElementException` | `saldo=0` — **FALHOU** | `ex=NoSuchElementException` — **PASSOU** | [CT03](evidencias/execucao.txt) |
| CT04 | consultar · C-B4 | consulta A | estoque.csv: ausente; movimentacoes.txt: ausente | `ex=UncheckedIOException` | `saldo=0` — **FALHOU** | `ex=UncheckedIOException` — **PASSOU** | [CT04](evidencias/execucao.txt) |
| CT05 | consultar · C-B5 | consulta A | estoque.csv: link para /proc/self/attr/exec (abertura OK, leitura falha); movimentacoes.txt: ausente | `ex=UncheckedIOException` | `fixture externa indisponível` — **NÃO EXECUTADO** | `fixture externa indisponível` — **NÃO EXECUTADO** | [CT05](evidencias/execucao.txt) |
| CT06 | consultar · C-B6 | consulta A | estoque.csv: ; ↵ ; movimentacoes.txt: ausente | `ex=IllegalStateException` | `ex=ArrayIndexOutOfBoundsException` — **FALHOU** | `ex=IllegalStateException` — **PASSOU** | [CT06](evidencias/execucao.txt) |
| CT07 | consultar · C-B7 | consulta A | estoque.csv: A ↵ ; movimentacoes.txt: ausente | `ex=IllegalStateException` | `ex=ArrayIndexOutOfBoundsException` — **FALHOU** | `ex=IllegalStateException` — **PASSOU** | [CT07](evidencias/execucao.txt) |
| CT08 | consultar · C-B7 | consulta A | estoque.csv: A;abc ↵ ; movimentacoes.txt: ausente | `ex=IllegalStateException` | `ex=NumberFormatException` — **FALHOU** | `ex=IllegalStateException` — **PASSOU** | [CT08](evidencias/execucao.txt) |
| CT09 | consultar · C-B2 (1 iteração sem match antes do match) | consulta B | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `saldo=4` | `saldo=4` — **PASSOU** | `saldo=4` — **PASSOU** | [CT09](evidencias/execucao.txt) |
| CT10 | consultar · C-B2 | consulta A | estoque.csv: A;0 ↵ ; movimentacoes.txt: ausente | `saldo=0` | `saldo=0` — **PASSOU** | `saldo=0` — **PASSOU** | [CT10](evidencias/execucao.txt) |
| CT11 | consultar · C-B3 | consulta null | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `ex=IllegalArgumentException` | `saldo=0` — **FALHOU** | `ex=IllegalArgumentException` — **PASSOU** | [CT11](evidencias/execucao.txt) |
| CT12 | consultar · C-B2 | consulta A | estoque.csv: A;-5 ↵ ; movimentacoes.txt: ausente | `ex=IllegalStateException` | `saldo=-5` — **FALHOU** | `ex=IllegalStateException` — **PASSOU** | [CT12](evidencias/execucao.txt) |
| CT13 | consultar · C-B2 | consulta A | estoque.csv: A;10 ↵ A;20 ↵ ; movimentacoes.txt: ausente | `ex=IllegalStateException` | `saldo=10` — **FALHOU** | `ex=IllegalStateException` — **PASSOU** | [CT13](evidencias/execucao.txt) |
| CT14 | registrar · R-B1 / C-B2 | saida A 3 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `retorno=true;ultima=A;log=A;3\|` | `retorno=true;ultima=A;log=` — **FALHOU** | `retorno=true;ultima=A;log=A;3\|` — **PASSOU** | [CT14](evidencias/execucao.txt) |
| CT15 | registrar · R-B1 / C-B2 | saida A 10 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `retorno=true;ultima=A;log=A;10\|` | `retorno=true;ultima=A;log=` — **FALHOU** | `retorno=true;ultima=A;log=A;10\|` — **PASSOU** | [CT15](evidencias/execucao.txt) |
| CT16 | registrar · R-B2 / C-B2 | saida A 11 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `retorno=false;ultima=;log=<ausente>` | `retorno=false;ultima=;log=<ausente>` — **PASSOU** | `retorno=false;ultima=;log=<ausente>` — **PASSOU** | [CT16](evidencias/execucao.txt) |
| CT17 | registrar · R-B3 / C-B2 | saida A 2 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: diretório no lugar do arquivo | `ex=UncheckedIOException;ultima=;log=<especial>` | `retorno=false;ultima=;log=<especial>` — **FALHOU** | `ex=UncheckedIOException;ultima=;log=<especial>` — **PASSOU** | [CT17](evidencias/execucao.txt) |
| CT18 | registrar · R-B4 / C-B2 | saida A×24000 1 | estoque.csv: A repetido 24000 vezes;2; movimentacoes.txt: link para /dev/full (Linux) | `ex=IllegalArgumentException;ultima=;log=<especial>` | `retorno=false;ultima=;log=<especial>` — **FALHOU** | `ex=IllegalArgumentException;ultima=;log=<especial>` — **PASSOU** | [CT18](evidencias/execucao.txt) |
| CT19 | registrar · R-B5 / C-B7 | saida A 1 | estoque.csv: A;abc ↵ ; movimentacoes.txt: ausente | `ex=IllegalStateException;ultima=;log=<ausente>` | `ex=NumberFormatException;ultima=;log=<ausente>` — **FALHOU** | `ex=IllegalStateException;ultima=;log=<ausente>` — **PASSOU** | [CT19](evidencias/execucao.txt) |
| CT20 | registrar · R-B1 / C-B2 | saida A 0 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `ex=IllegalArgumentException;ultima=;log=<ausente>` | `retorno=true;ultima=A;log=` — **FALHOU** | `ex=IllegalArgumentException;ultima=;log=<ausente>` — **PASSOU** | [CT20](evidencias/execucao.txt) |
| CT21 | registrar · R-B1 / C-B2 | saida A -2 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `ex=IllegalArgumentException;ultima=;log=<ausente>` | `retorno=true;ultima=A;log=` — **FALHOU** | `ex=IllegalArgumentException;ultima=;log=<ausente>` — **PASSOU** | [CT21](evidencias/execucao.txt) |
| CT22 | registrar · R-B1 / C-B3 | saida Z 0 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `ex=IllegalArgumentException;ultima=;log=<ausente>` | `retorno=true;ultima=Z;log=` — **FALHOU** | `ex=IllegalArgumentException;ultima=;log=<ausente>` — **PASSOU** | [CT22](evidencias/execucao.txt) |
| CT23 | registrar · R-B2 / C-B3 | saida Z 1 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `retorno=false;ultima=;log=<ausente>` | `retorno=false;ultima=;log=<ausente>` — **PASSOU** | `retorno=false;ultima=;log=<ausente>` — **PASSOU** | [CT23](evidencias/execucao.txt) |
| CT24 | registrar + consultar · R-B1, R-B1 / C-B2 (2 saídas no legado) | sequencia A 7 4 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `primeira=true;saldo=3;segunda=false;ultima=A;log=A;7\|` | `primeira=true;saldo=10;segunda=true;ultima=A;log=` — **FALHOU** | `primeira=true;saldo=3;segunda=false;ultima=A;log=A;7\|` — **PASSOU** | [CT24](evidencias/execucao.txt) |
| CT25 | registrar + getter · R-B1, R-B2 / C-B2, C-B2 (1 iteração sem match antes do match) | estado A | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `primeira=true;segunda=false;ultima=A;log=A;2\|` | `primeira=true;segunda=false;ultima=A;log=` — **FALHOU** | `primeira=true;segunda=false;ultima=A;log=A;2\|` — **PASSOU** | [CT25](evidencias/execucao.txt) |
| CT26 | registrar · R-B1 / C-B3 | saida X;Y -1 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `ex=IllegalArgumentException;ultima=;log=<ausente>` | `retorno=true;ultima=X;Y;log=` — **FALHOU** | `ex=IllegalArgumentException;ultima=;log=<ausente>` — **PASSOU** | [CT26](evidencias/execucao.txt) |
| CT27 | consultar · C-B2 | consulta A | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: A;3 ↵  | `saldo=7` | `saldo=10` — **FALHOU** | `saldo=7` — **PASSOU** | [CT27](evidencias/execucao.txt) |
| CT28 | consultar · C-B2 | consulta A | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: A;11 ↵  | `ex=IllegalStateException` | `saldo=10` — **FALHOU** | `ex=IllegalStateException` — **PASSOU** | [CT28](evidencias/execucao.txt) |
| CT29 | registrar · R-B2 / C-B4 | saida A 1 | estoque.csv: ausente; movimentacoes.txt: ausente | `ex=UncheckedIOException;ultima=;log=<ausente>` | `retorno=false;ultima=;log=<ausente>` — **FALHOU** | `ex=UncheckedIOException;ultima=;log=<ausente>` — **PASSOU** | [CT29](evidencias/execucao.txt) |
| CT30 | consultar · C-B7 | consulta A | estoque.csv: A;2147483648 ↵ ; movimentacoes.txt: ausente | `ex=IllegalStateException` | `ex=NumberFormatException` — **FALHOU** | `ex=IllegalStateException` — **PASSOU** | [CT30](evidencias/execucao.txt) |
| CT31 | registrar + consultar · Não se aplica (teste específico da revisão) | registrarSaida(A,2) | estoque A;10; pasta pai do diário inexistente | `ex=UncheckedIOException;saldo=10;ultima=;log=ausente` | Não se aplica | `ex=UncheckedIOException;saldo=10;ultima=;log=ausente` — **PASSOU** | [CT31](evidencias/execucao.txt) |
| CT32 | registrar + consultar · R-B1, R-B1 / C-B2 (2 saídas) | sequencia A 3 4 | estoque.csv: A;10 ↵ B;4 ↵ ; movimentacoes.txt: ausente | `primeira=true;saldo=7;segunda=true;ultima=A;log=A;3\|A;4\|` | `primeira=true;saldo=10;segunda=true;ultima=A;log=` — **FALHOU** | `primeira=true;saldo=7;segunda=true;ultima=A;log=A;3\|A;4\|` — **PASSOU** | [CT32](evidencias/execucao.txt) |

### Resumo observado

| Versão | Planejados | Executados | Passaram | Falharam | Não executados |
|---|---:|---:|---:|---:|---:|
| Original | 31 | 30 | 5 | 25 | 1 (CT05) |
| Revisada | 32 | 31 | 31 | 0 | 1 (CT05) |

Os 31 casos comuns permitem comparação direta; CT31 é adicional, específico da revisão. Para o legado, foram exercitados 6 de 7 caminhos básicos da consulta e 5 de 5 de registro, inferidos das condições e dos resultados. C-B5 ficou pendente. Não se afirma cobertura automática de 100% nem que as porcentagens de caminhos representem cobertura de linhas/decisões.

### Exemplos decisivos (evidência reproduzível)

- **CT14 e CT15:** o original retornou true e alterou o atributo, porém o diário estava vazio. A falha é coerente com o buffer não fechado. A revisão confirmou a gravação do conteúdo e o valor do atributo.
- **CT24:** com 10 unidades, duas tentativas de 7 e 4 unidades. Original: primeira=true, saldo=10, segunda=true, diário vazio. Revisado: primeira=true, saldo=3, segunda=false, diário A;7. A consulta foi feita em nova instância, demonstrando que a correção não depende apenas de estado em memória.
- **CT17:** o original retornou false ao tentar abrir um diretório como arquivo; a revisão sinalizou UncheckedIOException, distinguindo recusa de falha operacional.
- **CT32:** duas saídas válidas (3 e 4 unidades), diário revisado contém ambas as linhas, confirmando a substituição de um diário já existente; a consulta intermediária retorna 7.
- **CT31:** pai do diário inexistente; a gravação falhou, a revisão sinalizou UncheckedIOException, saldo permaneceu 10, atributo vazio e diário ausente.
- **CT20, CT21 e CT26:** quantidade 0/negativa e tentativa com delimitador foram aceitas pelo original e rejeitadas pela revisão, antes de criar o diário.

## 8. Etapa 3 — Correções e comparação antes/depois

### Contrato escolhido para a versão revisada

O código-base não fornece uma especificação de negócio completa. Adotou-se uma interpretação explícita: o CSV guarda **estoque inicial** por código e o TXT guarda cada saída persistida. Uma saída deve reduzir o saldo disponível para consultas e operações seguintes, inclusive após reiniciar o programa, sem atualizar dois arquivos independentemente.

- Formato dos arquivos: UTF-8, sem cabeçalho, uma linha por registro, duas colunas separadas por ponto e vírgula, sem campos entre aspas. Identificadores são sensíveis a maiúsculas/minúsculas; 1–64 caracteres de A–Z, a–z, 0–9, sublinhado e hífen. Não são permitidos delimitadores, quebras de linha, códigos vazios ou nulos.
- Saldo inicial: inteiro entre zero e Integer.MAX_VALUE; códigos únicos. Linhas inválidas causam erro contextual, mesmo se forem posteriores à linha procurada.
- Diário: `codigo;quantidade`, com quantidade inteira positiva. O diário ausente representa nenhuma saída; erros para ler arquivo existente não são ocultados. Movimentos não podem referir-se a produto inexistente nem exceder saldo restante.
- `consultarQuantidade`: retorna saldo real de produto cadastrado (inclusive zero); NoSuchElementException para produto inexistente, IllegalArgumentException para código inválido.
- `registrarSaida`: true apenas após persistência bem-sucedida; false para produto inexistente ou saldo insuficiente; IllegalArgumentException se código ou quantidade inválidos.
- Falhas de I/O: UncheckedIOException com causa; CSV/TXT corrompido: IllegalStateException com arquivo/linha (cause quando aplicável). Não há catches vazios.
- `ultimaMovimentacao`: último código com saída bem-sucedida **daquela instância**, começa vazio. Uma saída recusada não o altera.
- Cálculo: saldo = saldo inicial − soma das saídas válidas. Validação e commit sincronizados dentro da mesma JVM via trava estática. O diário é escrito em um arquivo temporário do mesmo diretório, fechado pela API Files.write e substituído com ATOMIC_MOVE. Se o sistema não suportar operação atômica, o erro é propagado, sem fallback silencioso. O código atualiza o atributo somente depois da substituição.

O limite de 64 caracteres, o tratamento da ausência de um código e o significado do diário são decisões de projeto da revisão; não eram especificados no enunciado. Os testes expressam esse contrato e os riscos levantados.

### Alterações implementadas

| Critério | Original | Revisado | Testes/achados |
|---|---|---|---|
| Segurança e validação | Código concatenado, aceita zero/negativos e dados inválidos | Lista permitida de caracteres, limites, quantidades positivas, validação integral do arquivo e diário | AE07–AE10, AE12–AE13; CT06–CT08, CT11–CT13, CT20–CT22, CT26, CT28, CT30 |
| Confiabilidade de I/O | Leitura e escrita sem fechamento; sucesso não garantido | try-with-resources, escrita temporária fechada, substituição atômica e exceções explícitas | AE03–AE06, AE18; CT04, CT14–CT18, CT29, CT31 |
| Integridade do saldo | CSV invariável e log ignorado | Saldo inicial menos saídas persistidas; trava compartilhada e commit único | AE11, AE16; CT24, CT27, CT28, CT32 |
| Estado do atributo | Alterado antes do fechamento (não existe close) | Alterado apenas após commit; recusas não modificam | AE14; CT14, CT16, CT24, CT25, CT31 |
| Legibilidade e organização | Regras de negócio, parsing e arquivos no mesmo método; contratos incompletos | Métodos auxiliares com responsabilidades claras, comentários e contratos documentados | AE01–AE02, AE15, AE17 |
| Erros e retornos | Falhas silenciosas ou exceções sem contexto | Recusa de negócio diferenciada de falhas técnicas e inconsistência de dados | AE05–AE08; CT04, CT17, CT19, CT29, CT31 |
| Portabilidade | Caminhos relativos obrigatórios e charset implícito | Construtor padrão compatível e alternativo com Path, UTF-8 explícito | AE15; CT31 |

### Comparação de complexidade

A estrutura dos métodos públicos foi alterada pela extração de auxiliares. Os grafos obrigatórios são exclusivamente do legado e possuem V(G)=7 e V(G)=5.

Para uma comparação auxiliar e transparente, a contagem de decisões **explícitas sem arestas de exceção** é: consulta original 3 (while + if + 1) versus revisada 2 (if + 1); registro original 2 (if + 1) versus revisado 3 (dois if + 1). Tratamos a condição composta `disponivel == null || quantidade > disponivel` como um predicado binário; contando curto-circuito como decisões distintas, o registro revisado teria 4 nesta contagem estrutural.

Aplicando a convenção de grafo completo de forma estimada somente aos métodos públicos revisados, agrupando exceções propagadas por origem/destino: consultar tem +1 para validação que pode lançar, +1 para carregarEstado que pode lançar e +1 para o if explícito, V estimado = 4; registrar tem +1 para validarCodigo, +1 para if quantidade, +1 para carregarEstado, +1 para condição de saldo e +1 para persistirMovimentos, V estimado = 6 (7 se separar curto-circuito). Não foram construídos grafos formais da versão revisada e essa estimativa não substitui os resultados obrigatórios. A complexidade dos auxiliares não está contida nessas métricas dos métodos públicos; a melhoria decorre de tratar situações antes ignoradas e separar responsabilidades, não necessariamente de diminuir o número total de decisões.

## 9. Limitações

- CT05 não executado: a condição externa necessária para erro após abertura não estava disponível. É previsto um Reader/factory simulada para ampliar a cobertura.
- CT18 usa recursos Linux e é identificado como não executado se o pré-teste falhar em outro ambiente.
- As garantias da revisão são limitadas a instâncias cooperantes na mesma JVM e a um filesystem que suporte substituição atômica. Não há controle transacional entre processos diferentes, edição manual concorrente, autenticação, autorização, proteção contra adulteração de arquivos/symlinks ou trilha de autoria. A trava estática é global por classe, reduz paralelismo; não houve teste de carga ou corrida por múltiplas threads. São melhorias potenciais: banco transacional, controle de acesso, locking entre processos e testes concorrentes.
- A substituição atômica evita que leitores cooperantes vejam um arquivo parcial; não equivale a prova de durabilidade após perda de energia, pois não é utilizado fsync explícito. Falhas durante a substituição dependem da semântica do sistema de arquivos. Não foram realizados testes de recuperação de desastre.
- A revisão carrega e regrava o diário em memória; custo cresce com histórico. Indicada para o cenário didático de arquivos pequenos. Escalas maiores exigem solução transacional.
- Dados legados precisam de reconciliação prévia: o diário antigo pode ter saídas inválidas ou ausentes, e o estoque inicial precisa representar o marco correto. Não se presume que a migração de dados históricos seja automática.
- A publicação em repositório público depende da conta GitHub do responsável. O pacote permite reproduzir localmente o projeto; não inclui URL de repositório inventada. Não inclua dados pessoais, segredos, arquivos reais ou credenciais na publicação.

## 10. Conclusão e referências

O código legado exibe uma combinação de falhas de persistência, validação, tratamento de erros e integridade do estoque. Com as convenções definidas, foram obtidas complexidades ciclomáticas de 7 e 5 para consulta e registro, respectivamente, com bases independentes de igual cardinalidade. A revisão preserva o original, explicita o contrato, diferencia falhas de recusas e torna o saldo dependente de saídas realmente registradas.

A execução de 30 casos no legado encontrou 25 falhas contra o comportamento desejado, e os 31 casos executados na revisão passaram, sem declarar como executado o teste CT05. A correção foi sustentada por resultados observáveis, inclusive conteúdo do diário e persistência de saldo em nova instância. A versão é adequada como exercício didático, não como sistema de estoque de produção sem medidas adicionais.

**Referências de trabalho**
- Enunciado da atividade individual — teste de caixa branca e revisão de código-fonte, cenário 2.
- Código-base `EstoqueArquivo` fornecido na imagem (linhas 1–46).
- Fórmula de McCabe V(G) = E − N + 2P, conforme enunciado; verificação independente por grau de saída e incidência das arestas.
- APIs padrão Java utilizadas no código: java.io, java.nio.file, java.util. Compilação e evidências com OpenJDK 21; diagramas elaborados em Graphviz DOT.

### Publicação no GitHub (etapa de entrega)

Depois de revisar os achados e validar os testes no computador do aluno, publique o conteúdo desta pasta como repositório **público**. No site GitHub, crie um repositório vazio chamado `atividade-caixa-branca` e envie todos os arquivos da pasta, preservando as subpastas; ou use o GitHub CLI autenticado:

```sh
git init
git add .
git commit -m "Analise estatica, grafos, refatoracao e testes"
git branch -M main
gh auth login
gh repo create atividade-caixa-branca --public --source=. --remote=origin --push
gh repo view --json url,visibility
```

Se o Git exigir nome/e-mail do autor, configure a própria identidade (preferencialmente e-mail noreply do GitHub) antes do commit. Confirme a visibilidade pública e copie a URL efetivamente fornecida pelo GitHub para entrega na plataforma, junto com a planilha. Respeite a regra de autoria individual e as políticas de integridade acadêmica; revise, compreenda, valide e ajuste o material em conformidade com a orientação docente.
# UX-atividade-caixa-branca
