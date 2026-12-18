# NeuroMatch Semantic Engine — arquitectura inicial

## Estado

Esta entrega acrescenta funções matemáticas independentes do fornecedor para comparar embeddings e combinar semelhança semântica com a pontuação lexical existente. Ainda não existe geração de embeddings, armazenamento vectorial ou chamada a um modelo externo. A API de recomendações continua a usar a linha de base lexical.

## Contrato do motor

O módulo app.neuromatch_semantic disponibiliza:

- cosine_similarity: valida dimensões e valores finitos e calcula semelhança do cosseno normalizada para o intervalo 0–1;
- hybrid_similarity: combina pontuação lexical e semântica com peso configurável;
- rerank_with_embeddings: reordena candidatos com vectores já fornecidos e remove os vectores do resultado devolvido.

A ponderação inicial de 40% lexical e 60% semântica é apenas um parâmetro técnico para experiências controladas, não um peso validado. Não deve ser activada em produção sem avaliação independente.

## Condições antes de ligar um fornecedor

1. Escolher o modelo com cobertura adequada para português e inglês e, se possível, outras línguas relevantes para a comunidade.
2. Medir qualidade em dados de teste avaliados por pessoas, comparando a linha de base lexical e a abordagem híbrida.
3. Definir se os embeddings serão calculados localmente ou por fornecedor externo. Uma chamada externa exige informação clara ao utilizador e autorização apropriada para os campos do perfil enviados.
4. Não enviar biografias completas, mensagens, documentos privados, emails ou dados de actividade. Começar apenas com palavras-chave, especialização e interesses que o próprio membro tornou públicos.
5. Definir retenção, eliminação, controlo de acesso, versão do modelo, dimensão dos vectores e custo por perfil.
6. Só depois decidir se PostgreSQL com extensão vectorial é necessário. Para o volume actual, não se deve acrescentar uma infraestrutura vectorial sem medições que a justifiquem.

## Interpretação

A pontuação híbrida mede proximidade entre representações textuais. Não é uma probabilidade de colaboração, uma avaliação da competência do investigador nem uma previsão de resultados científicos.
