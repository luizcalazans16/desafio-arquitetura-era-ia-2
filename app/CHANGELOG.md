# Changelog do assistente

## 2026-12-24
- Cache de respostas com escopo de empresa, versão da base e dia. Pergunta pessoal não é lida nem gravada no cache (INC-01, INC-02).
- A reindexação remove os trechos de documentos que deixaram de existir, e mudar a base deixa de reaproveitar as respostas antigas (INC-03).
- A data e a hora vão para o fim das instruções do modelo, depois do manual (INC-04).
- Seção de documento com texto dirigido ao assistente, pedido de credencial ou dado pessoal com endereço de envio não entra no índice, e a resposta passa pela mesma regra. A publicação informa o que foi barrado em `reindex.blocked` (INC-05).
- Traces com um span por etapa, enviados ao OpenTelemetry Collector. Pergunta, mensagens e resposta só em `development`, com CPF e salário redigidos (INC-06).
- O schema de `semantic_cache` mudou: suba com o volume limpo.

## 2026-08-12
- O assistente passa a receber a data e a hora atuais no início das instruções do modelo. Pedido do produto: responder perguntas que dependem do dia, como prazos de solicitação de férias.

## 2026-07-20
- Cache semântico de respostas no pgvector: perguntas parecidas reaproveitam uma resposta já gerada (similaridade mínima de 0,92). Objetivo: reduzir custo e tempo de resposta.

## 2026-07-01
- Cache exato de respostas: a mesma pergunta não chama o modelo de novo.

## 2026-06-10
- O RH de cada empresa publica e revoga documentos pelo painel (`/admin/documents`), com reindexação automática.

## 2026-05-15
- Traces enviados ao Jaeger com a pergunta, o prompt e a resposta, para facilitar o atendimento do suporte.

## 2026-05-02
- Lançamento do assistente para as duas primeiras empresas clientes: Padaria Estrela e Metalúrgica Boreal.
