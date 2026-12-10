# Segurança da SSciX

## Identificação do cliente para os limites de pedidos

A API guarda contadores atómicos no PostgreSQL em janelas de 600 segundos. Acções associadas a uma conta ou email continuam a usar esse identificador. Para os limites por IP, a API usa o endereço da ligação ou, quando configurado, um IP autenticado pelo frontend.

Em desenvolvimento directo e no Docker Compose, deixe as variáveis abaixo por definir. O Uvicorn corre com `--no-proxy-headers`. Esta opção deve ser preservada para que o endereço da ligação represente o par TCP.

Em homologação e, após validação, no Railway, Render ou Coolify:

1. Mantenha a API na rede privada. Proteja também o acesso directo ao serviço Next.js quando houver um proxy externo.
2. Configure o proxy de entrada para **substituir sempre** um cabeçalho dedicado por um único endereço IPv4 ou IPv6 verificado. Se existir uma cadeia de proxies, determine o endereço no primeiro ponto de confiança e valide os saltos seguintes. Um cabeçalho que aceite valores introduzidos pelo visitante permite falsificar a origem. O Next.js deve ser alcançável apenas pelo caminho que sanitiza esse cabeçalho.
3. Defina `SSCIX_INGRESS_IP_HEADER` no serviço web com o nome desse cabeçalho. Defina o mesmo segredo aleatório `SSCIX_PROXY_SECRET` nos serviços web e API. Gere pelo menos 32 bytes de entropia e guarde o valor na gestão de segredos.
4. Confirme o bloqueio do acesso por origens alternativas ao frontend, a substituição do cabeçalho, a separação dos contadores de dois clientes e a resposta 429 quando o mesmo cliente ultrapassa o limite. Verifique também os fluxos de login e recuperação. Mantenha os relógios sincronizados.

O Next.js valida o formato do IP e assina o endereço com HMAC-SHA256 e um carimbo temporal. A API verifica a assinatura e aceita uma diferença máxima de 60 segundos. Em caso de falha, aplica o limite ao endereço da ligação. A assinatura autentica o frontend. A veracidade do IP depende do proxy de entrada. Envios directos à API e acesso alternativo ao Next.js devem permanecer bloqueados. O cabeçalho interno e a assinatura devem ficar fora dos logs.

Para reverter, retire `SSCIX_INGRESS_IP_HEADER` e rode ou retire `SSCIX_PROXY_SECRET`. O sistema regressa aos contadores por endereço da ligação. Uma mudança de IP pode abrir um novo contador até à janela seguinte. Clientes que partilham o mesmo IP continuam a partilhar o respectivo limite.

## Cabeçalhos HTTP e cache

O Next.js envia `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff` e `X-Frame-Options: DENY`. A política de permissões desactiva câmara, microfone e geolocalização. Os carregamentos de imagens por ficheiro continuam disponíveis.

A API conserva `Cache-Control: no-store`. O frontend também impede o armazenamento de páginas privadas pelo proxy. Antes de permitir cache em páginas públicas, é necessário testar a mudança de visibilidade, a remoção de conteúdo e a invalidação na CDN. A CSP deve ser ensaiada primeiro em modo de relatório com o script de inicialização do tema, a hidratação Next.js e as integrações de publicidade. Configure HSTS no ponto de terminação HTTPS após validar os domínios abrangidos.
