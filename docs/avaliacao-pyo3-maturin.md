# Avaliação experimental de PyO3 e maturin na SSciX

A experiência parte de `30db4fe`, ponta da branch `codex/sscix-estudo-rust` à data da revisão. Foram conferidos os três documentos da primeira fase, o CLI, a referência Python e o benchmark. O backend continua em FastAPI com Python 3.12, PostgreSQL, SQLAlchemy e Alembic. A API de ensaio usa a versão FastAPI 0.163.2 do repositório. A imagem da API usa `python:3.12-slim`. O ensaio foi feito com CPython 3.12.16, rustc e Cargo 1.85.0, PyO3 0.25.1 e maturin 1.16.0. As dependências específicas estão fixadas no directório experimental.

## Implementação

O núcleo foi extraído para `kernel.rs`. O CLI conserva o formato e os códigos de saída anteriores e chama o mesmo núcleo usado pelo módulo PyO3. A referência Python e o benchmark da primeira fase continuam disponíveis. NumPy usa parsing numérico de lotes e operações vectorizadas em `int64`. Polars usa leitura eager de lotes com esquema `Int64` e reduções de coluna. Uma consulta lazy sobre o ficheiro não substituiria a validação byte a byte do contrato e a entrada deste ensaio já foi materializada em memória. Ambos partilham validação lexical em blocos, com faixa verificável antes das operações que poderiam exceder a precisão. Com o limite de cinco milhões de linhas de valor absoluto até um milhão, a soma dos quadrados cabe em `int64`. Em todos os motores, as regras aceitam CRLF, LF e fim de ficheiro após a última medição, além de zeros à esquerda.

A extensão recebe exclusivamente `bytes` imutáveis. `PyBytes.as_bytes()` fornece uma vista emprestada, sem converter a entrada numa lista nem copiar os bytes. A referência Python permanece viva durante a chamada. `allow_threads` liberta o GIL apenas durante o trabalho sobre a fatia imutável. O núcleo não acessa objectos Python nessa janela. A conversão do resultado e de erros para objectos Python acontece após o processamento. Uma função de comparação mantém o GIL sobre o mesmo núcleo. A conversão de `bytearray` para `bytes` pertence ao chamador e é medida à parte.

```mermaid
flowchart LR
  T["Teste ou benchmark"] -->|Pedido em memória| A["FastAPI experimental"]
  A -->|Bytes limitados| P["Selecção do motor"]
  P --> R["Núcleo Rust"]
  P --> N["Python, NumPy ou Polars"]
```

A aplicação ASGI em `http_demo.py` recebe um corpo binário, limita o tamanho antes de copiar, chama o motor numa thread e devolve JSON. A rota pertence exclusivamente a esta aplicação de ensaio. Os testes usam transporte ASGI em memória. A aplicação principal nunca importa o módulo e conserva rotas, autenticação, base de dados e configuração de arranque. Sem extensão, pedir explicitamente PyO3 produz erro 503 e os outros motores continuam disponíveis. Não há fallback silencioso. Entradas inválidas produzem 422 e o limite de bytes produz 413. O perfil experimental não tem a autenticação nem os limites globais de admissão necessários para exposição em rede.

## Empacotamento e manutenção

O build gerou um wheel `cp312-cp312-manylinux_2_34_x86_64`, instalado e testado no ambiente Python isolado. O wheel tem cerca de 232 KiB. O primeiro build observado compilou as dependências Rust em 14,48 s segundo o Cargo, sem incluir download, instalação nem build de imagem. A publicação de wheels exigiria matriz por arquitectura e política de libc, incluindo ensaios em ARM64 se necessária e smoke test dentro da imagem de destino. O wheel medido não verifica Alpine/musl nem outras versões de CPython. ABI estável só deve ser avaliada se um requisito de versões justificar essa opção.

Se aprovado num fluxo futuro, construir wheels num estágio isolado, com Cargo.lock, ambiente Python de ensaio fixado e verificação de dependências. Copiar o wheel para a imagem de execução e testar instalação, importação e execução. A imagem final dispensaria compiladores. Docker não estava disponível neste ambiente, pelo que a compatibilidade da imagem e o custo total de build ficam pendentes. Não foi alterado o Compose nem adicionado CI obrigatório. Uma futura tarefa de CI deve testar o modo sem extensão e o modo com wheel para cada plataforma suportada, antes de publicar o artefacto. A equipa teria de manter duas toolchains e verificar compatibilidade após actualizações de Python, PyO3, Rust ou da imagem base. [Empacotamento maturin](https://www.maturin.rs/) · [Concorrência em PyO3](https://pyo3.rs/main/parallelism)
