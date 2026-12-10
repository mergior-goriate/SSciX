# Arquitectura proposta para medições científicas

O esquema mostra o ponto de integração futuro. No protótipo actual, o utilizador chama o executável local e fornece um ficheiro por stdin. A aplicação existente não invoca Rust.

```mermaid
flowchart LR
  W["Next.js"] -->|HTTP existente| P["FastAPI"]
  P -->|SQLAlchemy| D["PostgreSQL"]
  P -.->|Lote validado, PyO3 opcional| R["Núcleo Rust"]
  R -.->|Resumo ou erro tipado| P
```

| Componente | Responsabilidade |
| --- | --- |
| Next.js | Interface, envio pela API existente ou por fluxo futuro de upload autorizado e apresentação do estado e resultado. |
| FastAPI | Sessão, autorização, quotas, validação inicial, contrato público, ligação ao armazenamento, persistência e auditoria. |
| PostgreSQL | Dados principais da aplicação. SQLAlchemy gere acessos e Alembic conserva a autoridade sobre alterações de esquema. |
| Rust | Validação do formato de cálculo, memória e trabalho limitados, agregação e erros de entrada. Sem credenciais, I/O de rede ou regras de permissões. |

## Contrato e execução

- **Protótipo v0.** Um campo por linha, sem cabeçalho, com inteiro decimal ASCII de ponto fixo, sinal negativo opcional e intervalo `[-1_000_000, 1_000_000]`. Aceita CRLF, LF ou última linha sem terminador. Limites de 32 bytes por linha incluindo terminador e cinco milhões de linhas. Rejeita campos extra, espaços, vazios, fracções, encoding inválido e valores fora do intervalo. O limite prova que a soma dos quadrados cabe em inteiro de 64 bits.
- **Resultado.** Uma linha ASCII `n,soma,soma_dos_quadrados,mínimo,máximo`. A unidade e a escala permanecem no contrato de importação. A média usa soma/n. A variância deve usar aritmética exacta ou uma fórmula numericamente estável apropriada à precisão exigida. O CLI devolve código 2 e erro em stderr para entradas rejeitadas, sem emitir resultados parciais.
- **Integração.** Introduzir uma função Python com estrutura de saída versionada e testes de equivalência. Se PyO3 for aprovado, converter buffers/lotes em blocos limitados e manter uma implementação Python de referência. Erros de entrada devem ser mapeados para resposta 422 e capacidade excedida para 413 ou 429, conforme a causa. Falhas internas devolvem erro de serviço com identificador de correlação, sem detalhes do ficheiro nem credenciais.
- **Trabalhos longos.** Começar com o menor limite que respeite o orçamento HTTP. Um timeout Python pode parar a espera sem interromper uma função nativa já em execução. Para cancelamento efectivo, isolar num processo com limite e terminação, ou adoptar worker em fundo. Um worker exigiria identificador de trabalho idempotente, confirmação após persistência, tentativas limitadas, prazo de execução, cancelamento, limite de fila e política de expiração de dados. Separar erros permanentes de falhas transitórias.
- **Serviço eventual.** Endpoint interno autenticado, contrato versionado e de tamanho limitado, prazo de chamada propagado, TLS na rede apropriada, timeouts de conexão e leitura, credenciais segregadas e retentativas só para operações idempotentes. FastAPI mantém autorização e persistência. Evitar transmitir ficheiros muito grandes num corpo JSON.

## Segurança, operação e reversão

Autorizar antes de ler dados do utilizador, aplicar limites ao tamanho e número de trabalhos por utilizador, reservar CPU e memória por processo e evitar expansão ilimitada de arquivos comprimidos. Para workers, usar processo sem privilégios, sistema de ficheiros de leitura quando possível, volume temporário com quota e acesso externo bloqueado por defeito. Reportar duração, filas, rejeições e erros por classe com identificador de correlação. Excluir amostras, conteúdos privados e segredos dos logs e limitar a retenção de ficheiros e resultados. Validar com testes de paridade, entradas fronteira, cancelamento e saturação.

O ensaio corre fora de Docker Compose. Se passar para PyO3, construir wheels com toolchain fixa numa etapa de build, testar importação na imagem Python de destino e copiar apenas o wheel para a imagem final. Confirmar compatibilidade com Python 3.12, arquitectura e libc. Para um futuro worker/serviço, compilar em modo release com lockfile e copiar o binário para uma imagem compatível e sem compilador. Configurar limites, concorrência e tempos por ambiente, injectar segredos apenas quando necessários, disponibilizar health check de prontidão para serviço ou sinal de vida para worker. Usar perfil opt-in no Compose de desenvolvimento. Rever dependências e licenças e fixar versões e imagens antes de integrar. [Build multi-stage](https://docs.docker.com/build/building/multi-stage/)

Para reverter uma extensão, desligar a opção e usar a implementação Python. Para reverter um worker, suspender novas submissões, drenar ou cancelar trabalhos com registo de estado e manter resultados já persistidos. O protótipo não altera Compose, imagens, esquema, aplicação, permissões ou produção.
