# NeuroMatch — adaptador local de embeddings multilingues

## O que foi acrescentado

O módulo app.neuromatch_semantic_provider introduz um adaptador opcional para o modelo multilingual MiniLM da família Sentence Transformers. O modelo foi escolhido como candidato inicial para uma experiência português/inglês; a sua qualidade no vocabulário científico da comunidade SSciX ainda precisa de ser medida.

O modelo é carregado apenas quando o adaptador é utilizado. A inferência é local, em CPU, e não envia os textos para uma API remota. A dependência sentence-transformers não é incluída no ambiente normal da API: instala-se apenas num ambiente de avaliação dedicado.

## Consentimento e minimização

A geração de embeddings exige consented=True em cada chamada. O texto é construído exclusivamente a partir de especialização, interesses e palavras-chave do perfil. Biografia, formação, experiência, publicações, mensagens, documentos e actividade não são incluídos. O texto é limitado a 2 000 caracteres.

O adaptador não persiste vectores, não altera a API pública e não activa recomendações semânticas em produção. O parâmetro de consentimento é uma salvaguarda da camada de serviço, não substitui um fluxo persistente de consentimento na aplicação. Esse fluxo tem de ser implementado antes de recolher embeddings de membros reais.

## Instalação isolada para avaliação

Num ambiente virtual de investigação, instalar a dependência opcional:

    pip install sentence-transformers

O primeiro carregamento descarrega o modelo indicado em MODEL_NAME. Para uma avaliação reproduzível, registar a versão instalada, a revisão exacta do modelo, o hardware, a língua dos exemplos e o tempo de inferência. Não executar este descarregamento durante o arranque normal da API.

## Próximas verificações

1. Construir um conjunto de pares/perfis em português e inglês, com avaliação humana e consentida.
2. Comparar lexical baseline, embeddings e pontuação híbrida com Precision@k, Recall@k, MRR e nDCG@k.
3. Medir latência, RAM e custo operacional em CPU.
4. Só depois implementar consentimento persistente, armazenamento com controlo de acesso e reindexação/eliminação.
5. Manter o recomendador lexical como fallback até a abordagem semântica demonstrar melhoria consistente.

Uma semelhança elevada não significa probabilidade de colaboração nem qualidade científica.
