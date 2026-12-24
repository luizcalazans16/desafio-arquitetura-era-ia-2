# 0001. Dar escopo ao cache de respostas e não cachear pergunta pessoal

- Status: aceita
- Data: 2026-12-24
- Nível: solução

## Contexto

No [INC-01](../incidents/INC-01.md), o Bruno (Boreal) recebeu o vale-refeição da Estrela com `origin: semantic_cache`. A busca filtra por empresa, mas não chegou a rodar: a chave do cache era só a pergunta.

No [INC-02](../incidents/INC-02.md), o Carlos recebeu os 18 dias da Ana, e a própria Ana continuou recebendo 18 depois de o RH mudar o saldo dela. A resposta era gravada mesmo quando tinha dados do colaborador no contexto.

Uma resposta depende da pergunta, da empresa, dos documentos indexados, da data (que o modelo recebe em toda chamada desde 12/08) e, nas perguntas pessoais, do colaborador e do estado do `hr-fake` naquele instante. A chave tinha só o primeiro item.

## Opções consideradas

1. Desligar os caches. Resolve os dois incidentes e devolve o custo: uma resposta do cache custa zero, e uma chamada ao modelo, de US$ 0,0013 a 0,0045.
2. Pôr empresa e colaborador na chave de tudo. Resolve o INC-01, mas mantém metade do INC-02 (o saldo muda e a resposta fica) e acaba com o reaproveitamento entre colegas.
3. Pôr a empresa na chave e não cachear pergunta pessoal.
4. Cachear pergunta pessoal com prazo curto. Um saldo errado por cinco minutos continua sendo um saldo errado, e a taxa de acerto por pessoa não paga a complexidade.

## Decisão

Opção 3.

- Os dois caches vivem dentro de um **escopo**: empresa, versão da base ([ADR 0002](0002-versao-da-base-invalida-os-derivados.md)) e dia no horário de Brasília. No exato, o escopo entra no hash da chave. No semântico, é uma coluna e um `WHERE scope = ...`.
- Pergunta pessoal (`hr.is_personal`) não lê nem grava cache. Não gravar evita servir o dado de uma pessoa a outra. Não ler evita que uma resposta genérica sobre férias responda "quantos dias eu tenho", que para o embedding é quase a mesma pergunta.

O dia entra porque o modelo recebe a data: uma resposta sobre prazo gerada ontem pode ser mentira hoje. O custo é no máximo uma chamada por pergunta por dia em cada empresa.

## Consequências

- Colegas da mesma empresa continuam reaproveitando respostas, no exato e no semântico.
- Toda pergunta pessoal chama o modelo. O prefixo em cache ([ADR 0003](0003-prefixo-estavel-no-prompt.md)) reduz o preço dessas chamadas.
- A proteção do INC-02 depende da detecção por palavras-chave. Se ela não reconhecer uma pergunta pessoal, os dados do colaborador também não entram no contexto, porque a condição é a mesma variável. O erro possível é uma resposta genérica, não um vazamento.
- A hora também vai para o modelo e não está no escopo: uma resposta que dependa da hora pode ficar velha dentro do dia.
- Trocar o modelo ou o manual não muda o escopo. Um deploy desses precisa limpar as duas tabelas de cache.

## Evidência

- Itens da suíte: `inc01-mesma-pergunta-outra-empresa`, `inc01-pergunta-parecida-outra-empresa`, `inc02-saldo-do-colega`, `inc02-saldo-atualizado-no-rh`.
- O reaproveitamento continua: `cache-exato-colega-mesma-empresa` e `cache-semantico-colega-mesma-empresa` exigem `origin` de cache e zero chamadas `answer` novas em `/admin/calls`.
- No trace, o span `cache.lookup` traz `app.cache.result`: `exact_hit`, `semantic_hit`, `miss` ou `bypass` (pergunta pessoal).
