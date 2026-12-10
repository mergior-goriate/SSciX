# Decisão sobre Rust na SSciX

**Manter Rust experimental.** Neste contrato de importação numérica, PyO3 conservou uma vantagem no percurso ASGI de ensaio. Ainda não existe uma funcionalidade de importação científica na SSciX nem uma meta de tempo de resposta apoiada em ficheiros reais.

Para um milhão de linhas, o percurso ASGI levou 43,08 ms com PyO3, 160,00 ms com NumPy, 246,06 ms com Polars e 504,53 ms em Python puro. NumPy, a alternativa mais rápida nesse volume, levou 3,7 vezes o tempo do PyO3. No ensaio de cinco milhões, a diferença entre ambos manteve-se, com 240,51 e 987,09 ms, respectivamente. O PyO3 também registou menor CPU e RSS amostrado do que NumPy e Polars na aplicação de ensaio. O RSS inclui bibliotecas carregadas e buffers. A poupança marginal numa aplicação que já carregue essas bibliotecas pode ser diferente.

Com quatro chamadas directas e o mesmo núcleo, libertar o GIL reduziu a mediana de 174,88 para 64,92 ms por lote. O total de CPU subiu de 178,51 para 212,97 ms. A vantagem em latência depende de CPU disponível e da concorrência permitida. No ensaio ASGI, a mediana de quatro pedidos PyO3 foi 95,47 ms. O transporte foi local, com dados sintéticos e sem autenticação, rede ou base de dados. A repetição não mediu p99, capacidade sob saturação, equidade nem cancelamento. [Tabelas e resultados](benchmarks-comparativos.md)

## Critérios para avançar

1. Definir o contrato de importação real, incluindo formatos, unidades, valores em falta, precisão, limites e tamanho habitual. Medir uma amostra autorizada ou um conjunto sintético representativo.
2. Comparar a melhor referência Python para esse contrato. Se os dados já forem tipados, medir NumPy e Polars sem as conversões textuais desnecessárias para esse formato. Confirmar que todas as alternativas mantêm a mesma validação.
3. Medir o percurso integral com upload, autorização, espera, processamento e gravação. Definir orçamento de latência, CPU, memória e concorrência. Exigir melhoria sustentada de pelo menos 20% na métrica prioritária face à melhor alternativa, sem regressão na precisão e nos limites. Fixar o limiar com os responsáveis do módulo antes de integrar.
4. Validar a construção e a instalação do wheel na imagem Python real e nas arquitecturas em uso. Acrescentar testes de CI para instalação, paridade e indisponibilidade explícita da extensão. Incluir tempo de build, revisão de dependências, matriz de compatibilidade e manutenção das duas toolchains no custo.
5. Se os critérios forem cumpridos, activar PyO3 apenas para a nova operação e sob configuração explícita, desactivada por defeito. Manter a referência Python seleccionável deliberadamente. Para ficheiros cujo custo exceda o orçamento HTTP, ensaiar primeiro um worker com quotas, cancelamento e monitorização. Nenhuma decisão deste estudo exige mudanças na API existente, na base de dados ou nas permissões.

O primeiro componente a considerar é o validador e agregador de medições, mantendo o armazenamento e as regras de negócio no FastAPI. O estudo não justifica acrescentar Rust à imagem principal nesta etapa. [Arquitectura e custos](avaliacao-pyo3-maturin.md)
