# Integração selectiva de Rust na SSciX

## Parecer

Manter a arquitectura actual. O primeiro candidato é a validação e agregação de medições numéricas para uma **futura importação científica**. O protótipo isolado demonstrou redução no tempo de processamento frente à referência CPython para esse formato. A SSciX ainda não tem esse fluxo, pelo que a medição não representa ganho no feed, na pesquisa ou na API. A introdução na aplicação depende de existir procura pela funcionalidade e de confirmação com dados, formatos e concorrência representativos. [Resultados e reprodução](benchmarks-rust.md)

## Auditoria da main

Base revista: `759a7d9`, obtida da `main` remota. A arquitectura observada inclui Next.js/React/TypeScript, FastAPI, SQLAlchemy, PostgreSQL e Alembic, com serviços web e API separados em Docker Compose. O proxy Next.js encaminha a API por HTTP privado. A API valida sessões, origem e permissões. O Compose de desenvolvimento contém PostgreSQL e Mailpit. Os testes existentes incluem pytest, Node e Playwright.

| Percurso | Evidência no repositório | Custo provável e decisão |
| --- | --- | --- |
| Contas, perfis, comunidades, mensagens, administração, blogues e comércio | `api/app/main.py` inclui os routers. `auth.py` e `security.py` gerem sessão, cookies, origem, Argon2 e limites. `message_storage.py` usa a biblioteca criptográfica existente. | Preservar autenticação, autorização, regras e gravações em Python. Perfil de CPU ainda não medido. |
| Feed, pesquisa e recomendações | `network.py` compõe consultas com agregações e paginação. `search.py` usa texto integral, normalização e trigramas no PostgreSQL. Migração `0009` define funções e índices. | Usar planos SQL e o script `api/scripts/measure_search.py` antes de considerar processamento externo. A visibilidade de conteúdos ficaria mais difícil de manter num segundo índice. |
| Relatórios e exportação | `analytics.py` executa agrupamentos SQL, traz durações para calcular a mediana em Python, gera a série e escreve CSV, com intervalo de até 366 dias. | Medir consultas, transferência de linhas, serialização e tempo de CPU em separado. Se a mediana se revelar cara, comparar primeiro uma agregação PostgreSQL equivalente. O CSV actual contém indicadores, sem equivalência directa com o protótipo de medições. |
| DOI, notícias e correio | `articles.py` consulta OpenAlex com timeout e resposta limitada. `web/app/noticias-ciencia/feed.ts` consulta o portal. `mail.py` usa SMTP ou HTTP. | Separar latência externa de CPU. Paralelizar importações bibliográficas futuras apenas com limites de concorrência e das quotas externas. |
| Tarefas e indexação | `api/scripts/academic_maintenance.py` limpa actividades temporárias e tem entrega opcional de eventos por HTTPS, com lotes de 100 e `SKIP LOCKED`. A transacção permanece aberta durante a chamada. `encrypt_messages.py` é manutenção dedicada. | Se a indexação for adoptada, verificar primeiro idempotência, duração das transacções e reprocessamento. Não há fila genérica de tarefas no Compose. |
| Imagens e dados científicos | `web/app/media.ts`, a rota proxy e `api/app/schemas.py` aplicam limites e validação de imagens. Comunidades e publicações incluem debates, colaboração e referências científicas. | Não foi encontrado um motor de cálculo, importação de datasets nem execução de simulações nesta revisão. Separar a eventual importação numérica do fluxo de imagens existente. |

Os custos na tabela são hipóteses extraídas do código. Não houve perfil de produção. Para escolher uma tarefa futura de paralelização, medir primeiro a distribuição de tamanho dos ficheiros, tempo de fila e CPU por execução. Dividir conjuntos independentes ou processar vários trabalhos em paralelo evita dependências entre linhas. Usar CPU e memória limitadas antes de aumentar o paralelismo interno.

## Candidatos

| Área | Decisão e condição |
| --- | --- |
| A — Cálculo científico | Candidato quando existirem requisitos para resumos, matrizes ou simulações e uma referência numérica verificável. Avaliar NumPy/SciPy e precisão, unidades e tolerância antes de escrever um motor novo. |
| B — Ficheiros | Primeiro protótipo. Validação em fluxo e agregação de inteiros escalados. Para CSV geral, JSON, ficheiros comprimidos ou formatos científicos, seleccionar parsers adequados e medir de novo com regras rigorosamente iguais. |
| C — Pesquisa | Manter o PostgreSQL. Avaliar Rust em deduplicação ou similaridade em lote se o perfil demonstrar custo material fora do SQL, com testes de qualidade da pesquisa e de visibilidade. |
| D — Tarefas assíncronas | Processamento longo ou sujeito a quotas pode justificar um worker. Medir primeiro com worker Python e isolar CPU, retentativas e cancelamento do pedido HTTP. |
| E — Segurança e validação | Usar Rust seguro para parsing limitado quando houver volume ou superfície suficiente. Manter validação de fronteira, bibliotecas criptográficas, autorização e sessões actuais. Segurança de memória não garante integridade semântica ou resistência a esgotamento de recursos. |

## Formas de integração

| Estratégia | Desempenho e operação | Quando usar |
| --- | --- | --- |
| PyO3 + maturin | Chamada local, evita rede e processo por tarefa. A conversão de objectos Python pode custar mais do que o cálculo. Acrescenta wheels por ABI/plataforma, testes de importação e risco de falha nativa no processo da API. | Preferida para um núcleo curto, puro e medido. Enviar buffers ou lotes grandes e usar `Python::detach` apenas em operações que não toquem em objectos Python. A libertação do GIL não torna uma chamada síncrona num trabalho de fundo. |
| Serviço Rust por HTTP ou gRPC | Isolamento e escala próprios. Acrescenta transporte, serialização, latência de rede, autenticação de serviço, imagem, alertas e custo permanente. | Apenas se vários consumidores, capacidade independente ou isolamento justificarem o salto. HTTP/JSON versionado é a primeira opção se o contrato for simples. gRPC exige uma necessidade demonstrada de streaming ou contratos gerados. |
| Worker Rust | Isola trabalhos longos e permite concorrência independente. Acrescenta armazenamento de trabalhos/resultados, filas, reentregas, observabilidade e controlo do ciclo de vida. | Preferível a um serviço síncrono para ficheiros grandes, se um worker Python não cumprir limites de custo ou capacidade. O binário deste ensaio é um executável de linha de comandos, sem fila. |

## Tecnologias avaliadas

| Tecnologia | Finalidade e decisão |
| --- | --- |
| Rust | Implementar o núcleo delimitado. O protótipo usa apenas a biblioteca padrão e proíbe `unsafe` no seu código. |
| PyO3 e maturin | Expor o núcleo e empacotar wheels quando se medir uma integração real. [PyO3](https://pyo3.rs/main/parallelism) · [maturin](https://www.maturin.rs/) |
| Tokio e Axum | Concorrência de I/O e HTTP para um serviço eventual. Limitar separadamente as tarefas CPU-bound. [Tokio](https://tokio.rs/tokio/tutorial) · [Axum](https://docs.rs/axum/) |
| Serde | Serialização com esquemas e limites para pedidos e resultados de serviço. Dispensável no formato fixo do ensaio. [Serde](https://serde.rs/) |
| Rayon | Paralelizar cálculo em lotes independentes se o perfil mostrar vantagem; limitar o número total de threads e processos. [Rayon](https://docs.rs/rayon/) |
| SQLx | Acesso PostgreSQL assíncrono quando um serviço for proprietário do seu armazenamento. Nenhuma credencial PostgreSQL para o núcleo de cálculo. [SQLx](https://docs.rs/sqlx/) |
| Polars | Referência para importação tabular e operações colunares, inclusive através da API Python. Comparar com NumPy e bibliotecas de leitura do formato quando houver workload real. [Polars](https://docs.pola.rs/) |
| Criterion.rs | Microbenchmarks dos kernels Rust após separar parsing, cálculo e interoperabilidade. O ensaio actual mede o processo completo num único harness. [Criterion.rs](https://bheisler.github.io/criterion.rs/book/) |

## Plano e critérios

1. **Auditoria e arquitectura.** Concluída para a revisão da `main`. Identificar um caso sem duplicação de lógica e documentar limites do conhecimento sobre produção.
2. **Protótipo.** Concluído para o formato numérico delimitado. Critérios cumpridos: compila, valida entradas, resume os valores e concorda com a referência Python. Nenhuma exposição HTTP, configuração ou migração.
3. **Avaliação.** Comparação inicial concluída. Antes de integrar, recolher uma amostra anonimizada ou representativa do formato real, medir o pipeline integral e comparar Python optimizado/Polars com o mesmo contrato. Fixar o orçamento de p95, CPU, memória e tempo de fila. Como critério inicial proposto, exigir pelo menos 20% de redução do p95 ou do custo por lote face à melhor referência, sem regressão funcional nem de recursos no limite.
4. **Integração controlada.** Só após confirmação do requisito e dos critérios anteriores. Integrar sob opção desactivada por defeito, com testes de equivalência, quotas e rollback. Começar pela função Python e medir a travessia PyO3. Se o trabalho não couber no orçamento HTTP, mover para execução em fundo. Validar primeiro em desenvolvimento e homologação. [Arquitectura e reversão](arquitectura-rust.md)
