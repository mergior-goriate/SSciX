# NeuroMatch — protocolo experimental de avaliação

**Estado:** protocolo preparado; recolha de dados e execução do benchmark ainda não iniciadas.  
**Âmbito:** comparação offline entre a linha de base lexical, embeddings multilingues locais e classificação híbrida.

## 1. Pergunta de avaliação

Em que medida cada método ordena perfis de investigadores segundo a relevância científica reconhecida por avaliadores humanos, em português, inglês e pares de línguas cruzadas?

A experiência avalia relevância percebida para descoberta de investigadores. Não mede qualidade científica global, mérito individual, probabilidade de colaboração ou resultados futuros de colaboração.

## 2. Métodos a comparar

Executar os três métodos sobre exactamente o mesmo conjunto de consultas e candidatos elegíveis:

1. **Lexical:** classificador lexical actualmente usado pelo NeuroMatch, sem alterações aos pesos durante o teste.
2. **Semântico:** embeddings produzidos pelo adaptador local `LocalMultilingualEncoder`, ordenados por similaridade do cosseno.
3. **Híbrido:** combinação da pontuação lexical e semântica através de `hybrid_similarity`. O peso lexical inicial de 0,4 é apenas um parâmetro experimental, não um valor validado.

Registar o identificador de versão do código, parâmetros, versão/revisão do modelo, versão da biblioteca, hardware e configuração de execução. Não ajustar parâmetros no conjunto de teste.

## 3. Dados e autorização

Usar apenas perfis sintéticos criados para o estudo ou perfis cujos titulares tenham autorizado, de forma explícita e informada, a utilização dos campos seleccionados para esta avaliação. A autorização para tornar um perfil público não equivale a autorização para gerar embeddings ou participar numa avaliação experimental.

Campos permitidos nesta experiência: especialização, interesses e palavras-chave científicas. Excluir biografias, contactos, formação, experiência, mensagens, documentos, publicações privadas, actividade, localização precisa e quaisquer atributos sensíveis.

A participação deve ser voluntária e revogável. Manter a chave que liga códigos pseudónimos a titulares separada do conjunto analítico, com acesso restrito. Definir prazo de conservação e processo de eliminação antes da recolha. Não enviar dados de perfis a serviços externos: a inferência semântica deste protocolo é local.

Não iniciar recolha com membros reais enquanto não existir um fluxo persistente de consentimento aprovado e operacional. O argumento `consented=True` do adaptador é apenas uma salvaguarda de serviço e não constitui, por si só, prova de consentimento.

## 4. Composição do conjunto

Construir consultas e candidatos em quatro estratos:

- português → português;
- inglês → inglês;
- português → inglês;
- inglês → português.

Incluir diversidade temática e perfis com diferentes níveis de especificidade. Documentar a distribuição por língua e área científica sem publicar atributos que permitam reidentificar participantes.

Separar os dados por **perfil de referência**, e não por par aleatório: nenhum perfil de referência usado no desenvolvimento ou ajuste pode aparecer como consulta no conjunto de teste. Manter um conjunto de desenvolvimento para decisões técnicas e um conjunto de teste bloqueado até à avaliação final. Guardar a lista de exclusão e a versão dos dados.

O tamanho final deve ser definido por análise de poder ou precisão estatística, considerando a diferença mínima relevante em nDCG@10, a variabilidade observada num piloto e a dependência entre consultas. Um piloto de viabilidade pode anteceder esse cálculo, mas não deve ser apresentado como evidência confirmatória.

## 5. Anotação humana

Apresentar aos avaliadores a descrição científica permitida dos perfis, sem pontuações, nomes dos métodos ou posições produzidas pelos algoritmos. Randomizar a ordem de apresentação e ocultar a identidade dos titulares.

Pergunta de anotação: **«Este perfil é cientificamente relevante para a descoberta de investigadores associada ao perfil de referência?»**

Escala:
- **1 — relevante:** existe proximidade temática ou complementaridade científica clara, sustentada pelos campos apresentados;
- **0 — não relevante:** não existe evidência suficiente de pertinência para esta consulta;
- **U — indeterminado:** a informação é insuficiente para um juízo responsável.

Obter, sempre que possível, pelo menos três avaliações independentes por par. Não converter automaticamente `U` em zero. Definir previamente a regra de adjudicação para desacordos e reportar concordância entre avaliadores. Para as métricas binárias actualmente implementadas, considerar relevante apenas o par que satisfizer a regra de consenso previamente registada; conservar as anotações individuais para análise de sensibilidade.

Os avaliadores devem declarar conflitos de interesse e receber instruções comuns. A decisão deve basear-se na pertinência para a consulta, não em prestígio, instituição, senioridade ou familiaridade com o investigador.

## 6. Execução e métricas

Para cada consulta, gerar uma lista ordenada de candidatos elegíveis por cada método. Usar o mesmo universo de candidatos, filtros de visibilidade e exclusões para os três métodos. Remover a própria pessoa consultante e duplicados. Perfis sem campos suficientes devem ser contabilizados como cobertura insuficiente, não silenciosamente descartados.

Métricas principais:
- Precision@5 e Precision@10;
- Recall@10;
- MRR;
- nDCG@10.

Usar `compare_methods` para executar a comparação: a função exige os mesmos identificadores de consulta, a mesma ordem e os mesmos juízos de relevância em todos os métodos, reduzindo o risco de comparar conjuntos diferentes. A função delega as métricas a `evaluate_rankings`. A implementação calcula médias macro e relevância binária. Não comparar resultados obtidos com diferentes universos de candidatos ou diferentes regras de elegibilidade.

Reportar métricas globais e por estrato linguístico. Apresentar número de consultas, número de pares anotados, cobertura, proporção de casos indeterminados e concordância entre avaliadores. Calcular intervalos de confiança por reamostragem ao nível da consulta/perfil de referência, não ao nível de pares tratados como independentes.

## 7. Desempenho operacional

Medir separadamente:
- tempo de carregamento do modelo (cold start);
- latência de geração de embeddings;
- latência total por consulta, incluindo ranking;
- consumo máximo e médio de RAM;
- utilização de CPU;
- dimensão do modelo e dos vectores;
- taxa de erros e perfis não processáveis.

Executar em hardware documentado, com versões fixas e número de repetições definido. Reportar mediana e percentis  p95, além de média e desvio-padrão quando adequados. Separar o custo de preparação/indexação do custo de consulta. Não extrapolar medições de uma máquina para custos de produção sem explicitar as hipóteses.

## 8. Critérios de decisão

Não activar embeddings em produção apenas por uma melhoria pontual. Antes de recomendar integração, exigir:

1. melhoria consistente de nDCG@10 no conjunto de teste, com incerteza estatística reportada;
2. ausência de degradação material de Precision@10 e Recall@10;
3. resultados aceitáveis em cada direcção linguística, sem ocultar disparidades pela média global;
4. latência, memória e custo compatíveis com a capacidade operacional;
5. revisão de privacidade, consentimento persistente, retenção, eliminação e reindexação;
6. fallback lexical funcional e monitorização de qualidade.

Os limiares quantitativos de aceitação devem ser aprovados antes de abrir o conjunto de teste. Se a evidência for inconclusiva, manter o método lexical e documentar a incerteza.

## 9. Formato de registo

Manter os dados identificáveis fora do repositório. O conjunto analítico deve usar códigos aleatórios e conter, no mínimo, os seguintes campos por consulta:

- `case_id`: identificador aleatório da consulta;
- `query_profile_id`: código pseudónimo, nunca o identificador público real;
- `query_language`: `pt` ou `en`;
- `candidate_ids`: códigos pseudónimos dos candidatos elegíveis;
- `judgements`: decisões individuais por candidato, com código do avaliador e valor `1`, `0` ou `U`;
- `split`: `development` ou `test`;
- `dataset_version`: versão imutável do conjunto.

Guardar os rankings gerados num artefacto separado, identificado pelo método, versão do código, parâmetros e data da execução. Não guardar texto de perfil ou embeddings no ficheiro de resultados.

## 10. Limitações e estado

Não existem ainda resultados experimentais nem um conjunto de dados anotado. Este documento estabelece o protocolo para reduzir enviesamento, fuga entre conjuntos e utilização não autorizada de dados. O próximo passo é aprovar o fluxo de consentimento e preparar um conjunto sintético de teste técnico; a avaliação com perfis reais depende de autorização e governação de dados adequadas.

Uma pontuação de similaridade, mesmo quando validada contra juízos humanos, continua a ser uma medida de ordenação para descoberta. Não deve ser apresentada aos utilizadores como probabilidade de colaboração ou como juízo sobre o valor de um investigador.

## 11. Ensaio técnico com dados sintéticos

O repositório inclui `api/tests/fixtures/neuromatch_synthetic_profiles.json` e o teste `api/tests/test_neuromatch_synthetic_benchmark.py`. O conjunto contém exemplos fictícios em português e inglês, incluindo consultas cruzadas entre línguas. Os vectores são pequenos vectores didácticos definidos manualmente; **não** foram gerados pelo modelo multilingue e não podem ser usados para afirmar que o modelo funciona ou que melhora recomendações reais.

O teste executa os três caminhos de pontuação — pesos lexicais da implementação actual, similaridade do cosseno e combinação híbrida — e entrega as ordenações a `compare_methods`. Serve para verificar o encadeamento técnico, a comparabilidade das consultas e o comportamento esperado num exemplo controlado. Não substitui a recolha de avaliações humanas, a medição de latência/RAM nem a experiência com embeddings reais.

Para executar localmente a partir de `api/`:

```bash
pytest -q tests/test_neuromatch_method_comparison.py tests/test_neuromatch_synthetic_benchmark.py
```

O resultado deste ensaio deve ser descrito como teste sintético de integração, nunca como benchmark científico ou validação de qualidade.

