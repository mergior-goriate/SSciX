# Benchmarks comparativos de Rust e Python

## Metodologia

Linux x86_64, kernel 6.18.64, afinidade de nove CPUs, Python 3.12.16 e Rust 1.85.0 em release. O harness gera ficheiros determinísticos e calcula o resultado esperado durante a geração. Cada motor é medido num processo Python próprio após aquecimento. Os motores directos recebem os mesmos bytes em memória. O CLI recebe o buffer por stdin, com arranque, pipe e saída incluídos. O fluxo ASGI recebe os bytes através do HTTPX em memória, acumula e converte o corpo, chama o cálculo numa thread e inclui resposta JSON e descodificação pelo cliente. A leitura de ficheiro aquecido foi medida à parte. Nenhum socket, upload real, proxy, autenticação ou base de dados participa no ensaio.

Há 20 repetições para 10 e 100 mil linhas, sete para 500 mil e um milhão e cinco para cinco milhões. A tabela de concorrência mede lotes de quatro trabalhos e reporta latência do lote e throughput total, com cinco repetições. Os tempos de CPU incluem utilizador e sistema, incluindo subprocessos no caso do CLI. O RSS amostrado soma processo e filhos a cada 5 ms. É memória residente do processo experimental, incluindo bibliotecas, buffers e instrumentação. O pico amostrado pode perder alocações breves. A amostragem e a temporização de fases acrescentam sobrecarga. Não houve ordem aleatória das implementações nem isolamento dedicado de CPU.

## Latência mediana por volume

| Motor | 10 mil (ms) | 100 mil (ms) | 500 mil (ms) | 1 milhão (ms) | 5 milhões (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Python | 6,18 | 59,39 | 394,79 | 632,06 | 2789,13 |
| NumPy | 2,04 | 23,10 | 117,01 | 194,70 | 916,67 |
| Polars | 2,86 | 21,10 | 143,32 | 219,15 | 1085,99 |
| CLI Rust | 2,29 | 6,71 | 34,01 | 60,30 | 342,02 |
| PyO3 | 0,35 | 3,61 | 22,77 | 37,42 | 197,52 |
| ASGI Python | 7,50 | 57,13 | 248,44 | 504,53 | 2506,41 |
| ASGI NumPy | 3,18 | 19,74 | 89,97 | 160,00 | 987,09 |
| ASGI Polars | 5,81 | 29,27 | 123,68 | 246,06 | 1221,69 |
| ASGI PyO3 | 1,98 | 6,53 | 23,56 | 43,08 | 240,51 |

## CPU, memória, throughput e cauda

| Motor | CPU p50, 1 M (ms) | RSS médio / pico, 1 M (MiB) | Throughput, 1 M (milhões/s) | p95, 10 mil (ms) | p95, 100 mil (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Python | 640,04 | 25,09 / 25,09 | 1,58 | 8,76 | 72,58 |
| NumPy | 204,15 | 46,94 / 46,94 | 5,14 | 4,05 | 29,33 |
| Polars | 247,34 | 86,71 / 88,35 | 4,56 | 4,83 | 27,35 |
| CLI Rust | 74,02 | 26,34 / 26,41 | 16,58 | 5,19 | 9,04 |
| PyO3 | 39,42 | 25,39 / 25,39 | 26,72 | 0,53 | 4,49 |
| ASGI Python | 507,60 | 62,81 / 65,58 | 1,98 | 12,52 | 77,14 |
| ASGI NumPy | 166,28 | 101,77 / 101,77 | 6,25 | 5,77 | 22,52 |
| ASGI Polars | 282,35 | 132,58 / 134,41 | 4,06 | 9,99 | 41,35 |
| ASGI PyO3 | 44,88 | 63,93 / 65,95 | 23,21 | 2,91 | 7,76 |

P95 tem resolução limitada com 20 observações. Os ensaios maiores e concorrentes têm amostras insuficientes para reportar P95 ou P99. O ficheiro [de resultados](../experiments/rust-medicoes/resultados-fase2.jsonl) contém a memória e a CPU para cada cenário.

## Concorrência e dimensão dos lotes

| Quatro trabalhos de 1 M linhas | Mediana por lote (ms) | CPU mediana por lote (ms) | Throughput (milhões/s) | Pico RSS (MiB) |
| --- | ---: | ---: | ---: | ---: |
| Python | 2662,13 | 2759,73 | 1,50 | 25,26 |
| NumPy | 790,51 | 1009,21 | 5,06 | 92,57 |
| Polars | 935,03 | 1374,48 | 4,28 | 136,09 |
| CLI Rust | 223,61 | 655,75 | 17,89 | 29,84 |
| PyO3 | 64,92 | 212,97 | 61,61 | 25,57 |
| ASGI Python | 2106,08 | 2155,08 | 1,90 | 103,75 |
| ASGI NumPy | 756,65 | 918,15 | 5,29 | 171,30 |
| ASGI Polars | 865,89 | 1218,70 | 4,62 | 214,47 |
| ASGI PyO3 | 95,47 | 235,78 | 41,90 | 104,11 |
| PyO3 com GIL | 174,88 | 178,51 | 22,87 | 25,54 |

| Tamanho de bloco | NumPy p50 (ms) | Polars p50 (ms) | PyO3 com chamadas repetidas p50 (ms) |
| --- | ---: | ---: | ---: |
| 64 KiB | 181,11 | 534,33 | 41,59 |
| 256 KiB | 194,70 | 219,15 | 35,14 |
| 1024 KiB | 288,26 | 333,45 | 35,55 |

A chamada PyO3 única sobre o mesmo milhão de linhas levou 37,42 ms. Os lotes Rust incluem divisão pelas quebras de linha, cópia de fatias de bytes e combinação dos resultados. Os ensaios exploratórios de 64 KiB e 1 MiB tiveram cinco repetições. Os lotes PyO3 foram medidos numa execução suplementar sequencial no mesmo ambiente.

## Etapas de leitura, validação e cálculo

| Medição sobre 1 M linhas | Mediana |
| --- | ---: |
| Leitura de ficheiro aquecido | 3,18 ms |
| Chamada Python → Rust com extracção de uma vista da entrada e retorno do tamanho | 64,06 ns |
| Cópia de bytearray para bytes | 0,26 ms |
| Serialização JSON de um resumo de cinco campos | 2,34 µs |
| NumPy · validação e preparação dos blocos | 160,09 ms |
| NumPy · conversão para formato numérico | 36,06 ms |
| NumPy · redução estatística | 1,45 ms |
| Polars · validação e preparação dos blocos | 145,43 ms |
| Polars · conversão para formato numérico | 70,11 ms |
| Polars · redução estatística | 2,34 ms |

A chamada de sonda mede também o custo do laço Python e o retorno de um inteiro. O caminho normal inclui validação e agregação, pelo que a diferença entre CLI e PyO3 não isola o custo da FFI. O núcleo Rust e a referência Python intercalam validação, parsing e soma numa passagem. Esses tempos não foram decompostos artificialmente. A serialização isolada mede a codificação JSON de um resumo e não o custo total da resposta ASGI.

## Limites e evidência de testes

A operação é específica a uma coluna e inteiros de ponto fixo. NumPy e Polars perdem parte da vantagem no validador textual comum. Num pipeline que já receba valores tipados ou um formato com outro contrato, o equilíbrio pode ser diferente. Não se inferem ganhos sobre CSV geral, upload real, worker, API de produção ou dados científicos representativos. Não houve ensaio Docker, ARM64 ou outras versões do Python.

Passaram 78 testes pytest e dois testes Cargo. O CLI original foi recompilado em release e testado com saídas válidas e inválidas. O wheel foi instalado e importado. Todos os cenários publicados foram verificados contra a mesma saída esperada, incluindo cinco milhões de medições.
