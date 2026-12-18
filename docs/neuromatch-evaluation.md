# NeuroMatch — avaliação de recomendações

## Objectivo

Antes de substituir ou combinar a classificação lexical com embeddings, o SSciX precisa de medir se as recomendações são úteis para investigadores. A avaliação não deve confundir semelhança textual com probabilidade de colaboração.

## Conjunto de avaliação

Cada caso representa um perfil de referência e contém um identificador de caso sem dados pessoais desnecessários, a lista de perfis considerados relevantes por avaliadores humanos, a lista ordenada de perfis devolvida pelo método e a versão do método e data da avaliação.

Os avaliadores devem julgar a pertinência científica com critérios definidos previamente. A recolha deve usar perfis públicos ou dados fornecidos com autorização explícita. Não incluir mensagens privadas, documentos privados, histórico de actividade ou dados de terceiros sem base legítima e consentimento aplicável. Os identificadores podem ser pseudonimizados.

O conjunto não deve ser fabricado a partir das próprias recomendações do algoritmo: isso criaria uma avaliação circular. Devem existir casos de teste separados dos exemplos usados para ajustar pesos ou parâmetros.

## Métricas implementadas

O módulo app.neuromatch_evaluation.evaluate_rankings calcula:

- **Precision@k:** proporção das primeiras k recomendações consideradas relevantes;
- **Recall@k:** proporção dos perfis relevantes encontrados nas primeiras k posições;
- **MRR:** posição da primeira recomendação relevante, convertida em recíproco;
- **nDCG@k:** qualidade da ordenação, dando maior peso aos resultados relevantes que aparecem primeiro.

As métricas são médias macro: cada perfil de referência tem o mesmo peso. A relevância é binária nesta versão. Uma avaliação futura poderá adoptar níveis graduais de relevância, por exemplo, afinidade temática, complementaridade metodológica e interesse explícito em colaboração.

## Comparação de métodos

A linha de base lexical do NeuroMatch deve ser comparada com qualquer novo método usando exactamente os mesmos casos e os mesmos valores de k. A experiência deve registar a versão do conjunto de avaliação, a versão e os parâmetros do algoritmo, as métricas por método e agregadas, a latência e o custo por pedido, as falhas, os perfis sem informação suficiente e a cobertura linguística.

Não adoptar embeddings apenas porque produzem pontuações aparentemente mais sofisticadas. A mudança só se justifica se melhorar de forma consistente a relevância humana, sem degradar latência, cobertura, privacidade ou custo.

## Limitações

As métricas implementadas avaliam ordenação, não causalidade nem sucesso futuro de colaborações. Uma pontuação elevada não prova que duas pessoas irão colaborar. Os resultados dependem da qualidade, diversidade e representatividade dos juízos humanos recolhidos. A avaliação deve reportar também a dimensão e a composição do conjunto de teste, bem como a concordância entre avaliadores.
