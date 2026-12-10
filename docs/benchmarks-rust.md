# Benchmark de validação e agregação de medições

## O que foi medido

A operação foi concebida para uma futura importação de medições em ponto fixo, por exemplo, valores de um sensor em milésimos da unidade indicada no ficheiro. Os números são sintéticos. A SSciX não executa hoje esta operação, portanto `baseline.py` é a linha de base nova em CPython. As duas implementações lêem o mesmo ficheiro por stdin com buffering, aplicam os mesmos limites e devolvem o mesmo resumo inteiro. A soma dos quadrados e os extremos foram verificados independentemente durante a geração dos dados.

O ensaio mede o percurso **arranque do processo + leitura + validação + cálculo + saída + espera pela saída do processo**. Cada execução usa processo novo e entrada criada previamente, com cache do sistema aquecida por uma ronda descartada. A ordem Python/Rust alterna entre rondas. Para as três dimensões foram usadas 11 execuções por linguagem em série. A dimensão maior foi repetida com quatro processos independentes em cinco lotes, totalizando 20 amostras por linguagem. Throughput é a mediana da razão entre linhas processadas e tempo total por lote. CPU é a mediana do tempo de utilizador mais sistema por processo. p95 usa o posto mais próximo por excesso e é indicativo com estas amostras pequenas.

Ambiente observado: Linux x86_64, afinidade de nove CPUs, CPython 3.12.16 e rustc 1.85.0 com optimização `-O`. Não houve isolamento dedicado de CPU. Ficheiros sintéticos incluem valores positivos e negativos. O maior tem cerca de 7 MB e 1 000 000 de linhas. Os tempos seguintes são uma execução do harness.

| Linhas por ficheiro | Processos | Linguagem | p50 (ms) | p95 (ms) | CPU p50 (ms) | RSS máximo (KiB) | Linhas/s |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 000 | 1 | Python | 19,23 | 37,00 | 18,77 | 13 696 | 50 839 |
| 1 000 | 1 | Rust | 1,61 | 2,11 | 1,46 | 13 696 | 473 682 |
| 100 000 | 1 | Python | 61,68 | 101,96 | 61,42 | 13 824 | 1 611 825 |
| 100 000 | 1 | Rust | 6,45 | 12,77 | 6,30 | 13 824 | 14 856 973 |
| 1 000 000 | 1 | Python | 456,03 | 512,94 | 455,76 | 13 824 | 2 191 618 |
| 1 000 000 | 1 | Rust | 41,85 | 45,45 | 41,47 | 13 824 | 23 757 550 |
| 1 000 000 | 4 | Python | 755,49 | 810,84 | 754,23 | 13 824 | 5 215 220 |
| 1 000 000 | 4 | Rust | 70,61 | 80,06 | 70,26 | 13 824 | 53 978 829 |

Em série com um milhão de linhas, a latência mediana foi **10,9 vezes inferior** e a CPU mediana passou de 455,76 para 41,47 ms. Com quatro processos, o throughput agregado do Rust foi **10,4 vezes o da referência Python**. Ao passar de um para quatro processos, o throughput multiplicou-se por **2,27 em Rust** e **2,38 em Python**. Este ensaio mede concorrência entre processos CLI, sem paralelismo interno, e a extrapolação para maior concorrência exige novas medições. `ru_maxrss` devolveu os mesmos máximos nesta execução e pode reflectir memória do processo lançador antes de `exec`. O ensaio não distingue o consumo de memória entre implementações. Medir picos após `exec` e memória agregada por cgroup em homologação.

## Reproduzir e testar

A partir da raiz do repositório, num sistema Linux com Rust, Cargo e Python 3.12:

```sh
cd experiments/rust-medicoes
cargo test --locked --offline
cargo build --release --locked --offline
python benchmark.py ./target/release/sscix-medicoes
printf '100\n-200\n50\n' | ./target/release/sscix-medicoes
```

A última linha devolve `3,-50,52500,-200,100`. Onde só houver rustc, é possível executar `rustc --edition=2021 --test main.rs -o /tmp/sscix-test` e compilar com `rustc --edition=2021 -O main.rs -o /tmp/sscix-medicoes`. Foram efectivamente executados a compilação Cargo em modo release, os dois testes Rust, 12 casos de contrato por implementação e a validação da saída em todas as amostras do benchmark. As duas implementações aceitaram exactamente 5 000 000 de linhas e rejeitaram a linha adicional sem saída parcial. Nenhum resultado parcial é escrito para entradas inválidas.

## O que falta medir

A amostra de 1 000 linhas é sensível ao custo de arranque. A execução usa CSV numérico sem aspas, dados sintéticos, ficheiro local e disco aquecido. A comparação foi feita com CPython e biblioteca padrão. Ainda não quantifica o tempo de upload, disco frio, leitura de formatos científicos reais, conversões PyO3, rede, worker, PostgreSQL, latência da API ou impacto em pedidos concorrentes. Também não mede precisão de ponto flutuante nem compara com parsers optimizados.

Antes de decidir a integração, medir a variante Python melhor adaptada, como NumPy ou Polars, sob as mesmas regras de validação e precisão. Repetir com amostras reais autorizadas ou dados sintéticos equivalentes, separando upload, validação, cálculo e persistência. Medir p50, p95 e p99 com mais amostras, CPU, RSS após arranque, memória agregada, latência da fila, perdas de throughput e custo por lote num limite operacional de CPU e memória. Medir pequenas chamadas e lotes grandes antes de escolher PyO3 ou worker. [Critérios de integração](analise-integracao-rust.md)
