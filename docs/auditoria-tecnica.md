# Auditoria técnica da SSciX

A referência da auditoria é a branch `main` em `759a7d9`. O frontend é Next.js 16 com React e TypeScript. O backend é FastAPI com SQLAlchemy e PostgreSQL, com 14 revisões Alembic e imagens Docker separadas. O Next.js protege a navegação privada e encaminha a API. A verificação de sessão, permissões e visibilidade pertence à API. As bases de dados e as sessões da SSciX são independentes das do portal Sussurros do Saber.

| Área | Estado inicial e impacto | Alteração ou trabalho pendente | Verificação |
| --- | --- | --- | --- |
| Rate limiting | Prioridade alta. Login, registo e recuperação usam limites pelo IP da ligação, que pode ser partilhado no proxy. Os limites por email e conta têm chaves próprias. | Encaminhamento autenticado, opcional, com limites PostgreSQL preservados. Activação depende da validação do proxy de entrada. | Testes de assinatura, endereço malformado, cabeçalhos externos, prazo e contadores independentes. |
| Autenticação | Argon2, cookies HTTP-only, origem exacta nas rotas de conta, sessões e tokens armazenados como hashes. A conta tem confirmação, recuperação, troca de email e palavra-passe, desactivação e eliminação. O cookie seguro depende de `APP_ORIGIN` HTTPS. | Validar HTTPS e origem em homologação. Medir falhas de envio de email sem incluir códigos ou tokens. | Suites de conta e de navegador. |
| Segurança HTTP | Cabeçalhos de tipo, referência e enquadramento já presentes. O tema usa um script inline e há integrações de publicidade que exigem ensaio de CSP. | Adicionada política de permissões de câmara, microfone e geolocalização. CSP em modo de relatório e HSTS ficam para homologação. | TypeScript e compilação do frontend. |
| Backend / autorização | Rotas de membros ligadas a `require_member`; administração usa funções próprias e limita o moderador à comunidade. Os módulos de conteúdos aplicam os filtros de visibilidade na consulta SQL. | Alargar a cobertura das combinações de funções, tipos de conteúdo e estados; testar também as rotas que servem ficheiros. | Suite de administração e privacidade. |
| Frontend | Proxy por lista de cabeçalhos permitidos, limites de corpo e validação de caminhos. Tipos de resposta consumidos localmente em vários módulos. | Rever os contratos que mudam em conjunto. Definir lint e acrescentar testes de componentes quando houver regras de lint acordadas. | Verificação TypeScript, testes Node e Playwright. |
| Base de dados | Migrações Alembic, restrições, índices e chaves compostas nos modelos. O Docker aplica migrações antes de iniciar o serviço. | Ensaiar restauro e actualização a partir de uma cópia sanitizada do esquema anterior. Nenhuma migração nova é necessária para estas alterações. | Instalação do esquema com a suite PostgreSQL. |
| Desempenho e cache | A API usa `no-store`; isso protege respostas de sessão e conteúdo cuja visibilidade pode mudar. O feed usa consultas agregadas. Métricas e pesquisa merecem medição com dados de volume representativo. | Usar `api/scripts/measure_search.py` e analisar planos de consultas antes de propor índices. Ensaiar cache em conteúdo editorial público com invalidação de alterações e remoções. | Pendente de dados representativos e CDN de homologação. |
| CI/CD | Suites da API e Playwright já existentes, sem workflow na branch de referência. | CI com PostgreSQL isolado, testes Node, compilação e Playwright em Compose. Depois da primeira execução, exigir revisão e verificações na `main` conforme os recursos do repositório. | Validação integral do workflow depende de execução no GitHub. |
| Documentação | README ainda apresentava o projecto como uma primeira versão limitada. | Inventário de módulos actualizado. Configuração, testes e reversão documentados. | Revisão de rotas, Compose e manifestos. |
| Deployment | Compose, Render e Dockerfiles existentes. A API possui verificação SQL em `/api/v1/health`. | Validar HTTPS, rede privada, saúde, backups, restauro, logs e reinícios em homologação. Render permanece disponível. | Pendente de acesso a uma instância isolada. |
| ORCID | Identificador declarativo com formato e dígito de controlo. | Integrar verificação oficial só após obter credenciais e definir como provar a associação à conta. | Pendente de aplicação ORCID de ensaio. |
| Colaboração científica | Comunidades, membros, debates, participação em leituras e revisões existem. | Modelar projectos e permissões sobre os componentes existentes; tarefas, ficheiros e acompanhamento requerem desenho próprio. | Suite académica cobre os fluxos existentes. |
| Publicações e DOI | Importação por DOI via OpenAlex, com referências no feed e nos debates. | Expandir metadados, autoria e afiliações. O registo de DOI requer confirmação do registador. | Suite de referências e visibilidade. |
| Directório institucional | Pesquisa de investigadores filtrável e afiliações académicas; existem pedidos institucionais. | Definir entidades e critérios de verificação antes de criar um directório mais abrangente. | Suites de pesquisa, perfis e afiliações. |
| Eventos científicos | Oportunidades e actividades já têm superfícies próprias. | Definir calendário, evento, organizador e inscrições, reutilizando os dados de oportunidades onde aplicável. | Módulo dedicado pendente. |
| Integração Sussurros | `/noticias-ciencia` consome API pública, versionada e de leitura, sob configuração. | Validar contratos em homologação, indisponibilidade e remoções. | Testes Node do catálogo de notícias. |
| Observabilidade | Health check HTTP com verificação da ligação PostgreSQL e auditoria administrativa. | Adicionar métricas de latência, falhas de email e respostas 429, com alertas e sem segredos ou dados de sessão. | Pendente de homologação. |

## Homologação e reversão

Suba as duas imagens e um PostgreSQL isolado. Configure `APP_ORIGIN` como a origem externa e `API_INTERNAL_URL` como o endereço privado da API. Em Coolify, aponte o frontend para a API através da rede interna e publique só o frontend. Use um serviço de correio de ensaio. Preserve os volumes em reinícios, agende cópias de segurança e confirme o restauro noutro ambiente. Verifique `/api/v1/health`, o registo, o login, a revogação de sessões, os limites e os fluxos administrativos. Active o encaminhamento opcional apenas com as condições de [segurança do proxy](seguranca.md).

Para reverter esta revisão, retire a configuração opcional do proxy ou volte às imagens anteriores da API e do frontend. Esta revisão mantém o esquema e as dependências do projecto. Preserve os volumes e a base de dados durante a troca de imagens.

## Ordem das próximas entregas

1. Validar o CI e confirmar as regras de integração da `main`. Rever branches remotas, incluindo as integradas por squash, antes de qualquer limpeza. A referência local inclui 44 refs remotas alcançáveis pela `main`, incluindo a própria `main` e a referência `origin/HEAD`.
2. Homologar os proxies, a política HTTP, o restauro e as métricas. Medir as consultas antes de decidir sobre cache partilhada e índices.
3. Evoluir ORCID, projectos, publicações, directório e eventos em alterações independentes. Validar a integração editorial por contrato e manter o login separado.
4. Escolher uma licença com o proprietário. O repositório de referência não contém ficheiro de licença. MIT permite reutilização ampla com preservação do aviso; Apache 2.0 inclui condições explícitas de patentes; AGPLv3 exige disponibilização do código modificado a utilizadores que interajam com o programa pela rede.

## Resultados locais

- PostgreSQL 17 com `C.UTF-8`: 23 testes passaram. A suite aplicou as migrações numa base vazia e verificou sessões, funções administrativas, moderação, auditoria, métricas e CSV.
- PostgreSQL 17 com locale `C`: a pesquisa de `EDUCAÇÃO` falhou no teste de feed. A função de normalização existente depende de `lower()`, cujo tratamento de letras acentuadas depende da configuração regional. A CI fixa `C.UTF-8` para a base de ensaio. Verifique a configuração em homologação; corrigir bases existentes requer avaliar as funções e os índices dependentes.
- Frontend: três testes Node passaram, assim como a verificação TypeScript e a compilação de produção.
- Playwright com a infra-estrutura Compose e o teste do proxy de entrada real permanecem por validar.
