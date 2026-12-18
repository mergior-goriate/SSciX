# NeuroMatch — primeira implementação

## Estado

Esta entrega introduz a primeira versão funcional da API de recomendações do SSciX Intelligence. É uma linha de base explicável, sem embeddings ou redes neurais treinadas.

## Endpoint

`GET /api/v1/intelligence/neuromatch/recommendations?limit=10`

Requer sessão autenticada. O parâmetro `limit` aceita valores entre 1 e 20.

A resposta contém o identificador público do perfil, nome, instituição, especialização, fotografia, pontuação de afinidade, tópicos coincidentes e razões legíveis.

## Método de classificação

A versão inicial calcula a similaridade de Jaccard entre conjuntos de termos normalizados:

- Palavras-chave: 55%.
- Especialização: 30%.
- Interesses científicos: 15%.

A pontuação é uma medida heurística de correspondência textual, não uma probabilidade de colaboração nem uma avaliação científica validada. Os pesos deverão ser revistos com avaliação humana e métricas de relevância.

## Privacidade e limites

A consulta considera apenas perfis públicos, activos e não ocultados pela moderação. Não utiliza biografias, mensagens privadas, documentos privados, histórico de actividade ou dados institucionais restritos. Perfis privados nunca são candidatos.

A primeira versão limita a 1 000 os perfis candidatos recuperados por pedido e aplica limite de frequência por utilizador. Esta limitação é deliberada para manter previsível o custo da consulta enquanto a solução é avaliada.

## Evolução

A próxima etapa poderá introduzir embeddings multilingues e pesquisa vetorial, mantendo a mesma resposta da API e comparando a qualidade dos resultados com esta linha de base. Só deverá avançar após definir fontes de texto autorizadas, avaliação de relevância e monitorização de custos.
