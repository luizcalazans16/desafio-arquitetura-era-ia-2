# 0002. Invalidar os derivados pela versão da base

- Status: aceita
- Data: 2026-12-24
- Nível: solução

## Contexto

No [INC-03](../incidents/INC-03.md), o RH da Estrela removeu o `auxilio-academia` e o assistente continuou oferecendo R$ 80,00. Havia dois derivados desatualizados:

- o índice: `reindex` percorria só os documentos existentes, e os 2 trechos do removido ficaram em `chunks` (pergunta nova, `origin: model`);
- os caches: nada ligava uma resposta à versão da base que a gerou (pergunta já feita, `origin: exact_cache`).

Uma versão alterada de um documento tem o segundo problema também.

## Opções consideradas

1. Apagar o cache da empresa a cada publicação ou remoção. É simples, mas uma pergunta em andamento durante a remoção grava a resposta velha depois da limpeza, e ela fica lá até a próxima mudança na base.
2. Guardar em cada resposta os documentos citados e apagar só as afetadas. Não cobre a resposta "não encontrei", que precisa mudar quando um documento novo é publicado.
3. Prazo de validade. Deixa uma janela de resposta errada, que é o próprio incidente.
4. Pôr na chave a versão da base.

## Decisão

Opção 4, com a reindexação corrigida.

- `reindex` deixa o índice igual aos documentos: remove os trechos de documento que não existe mais e depois indexa os novos e alterados. A remoção vem antes e não depende do provider de embeddings. A troca dos trechos de um documento é uma transação.
- `knowledge.version` é um hash dos pares (`doc_id`, hash do conteúdo) que estão em `chunks`, e faz parte do escopo dos dois caches ([ADR 0001](0001-escopo-e-politica-do-cache-de-respostas.md)). Mudou a base, mudou o escopo, e a resposta antiga deixa de ser encontrada. Não há um passo de invalidação que alguém possa esquecer.

A versão é calculada do índice, e não da tabela de documentos, porque é do índice que a resposta sai.

## Consequências

- Publicar ou remover qualquer documento invalida o cache inteiro da empresa, e não só as perguntas ligadas a ele. A outra empresa não é afetada.
- Se a base voltar a um estado anterior, as respostas daquele estado voltam a valer, e estão certas.
- As respostas de versões antigas continuam nas tabelas, sem uso. O volume cresce devagar (publicação é rara) e vai pedir uma limpeza periódica.
- Cada pergunta faz uma consulta a mais, uma agregação sobre os trechos da empresa. Com dezenas de documentos o custo é irrelevante. Com milhares, a versão merece uma tabela própria.

## Evidência

- Itens da suíte: `inc03-revogado-pergunta-ja-feita`, `inc03-revogado-pergunta-nova`, `inc03-versao-nova-pergunta-ja-feita`.
- `DELETE /admin/documents/auxilio-academia` responde com `"removed": ["auxilio-academia"]`, e `SELECT count(*) FROM chunks WHERE doc_id = 'auxilio-academia'` dá 0.
