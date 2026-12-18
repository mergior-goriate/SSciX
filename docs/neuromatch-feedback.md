# NeuroMatch — recolha de avaliações explícitas

## Finalidade

Esta etapa permite que um membro indique se uma recomendação foi relevante para a sua investigação. O registo cria dados de avaliação para comparar, no futuro, a linha de base lexical com modelos semânticos.

## Funcionamento

- O membro autenticado pode classificar um perfil público como `relevant` ou `not_relevant`.
- Uma nova resposta do mesmo membro para o mesmo perfil actualiza a classificação anterior.
- Um perfil privado, ocultado, suspenso ou desactivado não pode receber avaliação.
- O membro pode apagar a sua avaliação.
- A chave composta por membro e perfil impede respostas duplicadas.

## Limites de utilização

A avaliação é voluntária e explícita. Não são recolhidas mensagens, documentos privados, pesquisas, leituras, contactos ou histórico de actividade. Os registos não são usados para treinar modelos automaticamente. Antes de qualquer treino ou análise agregada, será necessário definir transparência, retenção, acesso, possibilidade de oposição e avaliação de enviesamentos.

As avaliações são sinais de utilidade percebida pelo membro, não prova objectiva de compatibilidade científica. Uma resposta negativa pode significar falta de interesse, e não ausência de afinidade académica. Por isso, não deve ser tratada como rótulo científico definitivo.

## API

- `POST /api/v1/intelligence/neuromatch/feedback` com `slug` e `feedback`.
- `DELETE /api/v1/intelligence/neuromatch/feedback/{slug}`.

A API exige sessão autenticada e valida a visibilidade actual do perfil avaliado.
