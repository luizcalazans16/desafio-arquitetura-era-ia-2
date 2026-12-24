# 0003. Manter estável o prefixo do prompt

- Status: aceita
- Data: 2026-12-24
- Nível: software

## Contexto

No [INC-04](../incidents/INC-04.md), o custo por chamada foi de US$ 0,0013 para US$ 0,0045 em 12/08, sem mudança de volume, de modelo ou de preço. Nesse dia, a data e a hora entraram no **começo** do system prompt.

O provider cobra a 10% a entrada repetida, desde que o prefixo em comum com uma chamada recente tenha 1.024 tokens ou mais. A data com microssegundos nos primeiros caracteres torna cada prefixo único, e o manual, a maior parte da entrada, passou a ser cobrado inteiro em toda chamada.

## Opções consideradas

1. Tirar a data. Resolve o custo e desfaz uma feature pedida pelo produto.
2. Arredondar a data para o dia e deixar no começo. O prefixo fica estável por um dia, mas o modelo perde a hora.
3. Mover a data para depois do manual.

## Decisão

Opção 3. O prompt vai do mais estável para o mais variável: manual, data e hora, pergunta, empresa e contexto. Nada que mude entre chamadas pode vir antes do manual.

## Consequências

- O manual é cobrado a 10% nas chamadas feitas até 5 minutos depois de outra, em qualquer empresa. A latência cai junto.
- Com mais de 5 minutos sem perguntas, a primeira chamada paga o preço cheio.
- Quem editar `prompt.py` precisa manter a ordem. O defeito não gera erro, só fatura, e por isso é a suíte que o vigia.

## Evidência

- Item da suíte: `inc04-prefixo-reaproveitado` exige `cached_tokens >= 1024` na segunda de duas chamadas seguidas.
- A data continua no prompt: `app/tests/test_prompt.py`, e o atributo `gen_ai.input.messages` do trace em `development`.
- Medição: ver a tabela de custo no fim do [INC-04](../incidents/INC-04.md).
