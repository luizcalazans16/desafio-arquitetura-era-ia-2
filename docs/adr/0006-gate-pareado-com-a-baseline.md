# 0006. Aprovar versões por comparação pareada com a baseline

- Status: aceita
- Data: 2026-12-24
- Nível: solução

## Contexto

Os seis incidentes responderam `200`. Nenhum teste de disponibilidade os pegaria, e uma média também não: a aplicação recebida passa em 18 dos 37 itens da suíte, e uma versão que conserta três itens e quebra um que é crítico tem média melhor.

## Opções consideradas

1. Nota mínima sobre a média. Não diz o que piorou e aceita trocar um item crítico por dois fáceis.
2. Exigir 100% sempre. Não distingue uma regressão de uma falha antiga e conhecida, e empurra o time a apagar item.
3. Comparar cada item com o mesmo item na baseline.

## Decisão

Opção 3, em `evals/gate.py`. Um item reprova o gate quando:

| Baseline | Agora | Resultado |
|---|---|---|
| passava | falha | reprova: regressão |
| qualquer | falha, e é de incidente ou ataque | reprova: incidente nunca volta |
| não existia | falha | reprova: item novo entra passando |
| qualquer | erro do avaliador | reprova: avaliador quebrado não aprova ninguém |
| existia | sumiu da suíte | reprova: apagar o teste não conserta |
| falhava | falha, sem ser incidente nem ataque | não reprova: falha conhecida |

A marca de incidente também é lida da baseline: tirar o campo do item não o tira da regra.

A baseline é o relatório da aplicação recebida, gerado na tag `v1-baseline`. Ela não é regenerada: é o ponto fixo que diz o que esta arquitetura conserta. Os avaliadores são código, sem modelo como juiz, para que o mesmo commit dê sempre o mesmo resultado.

## Consequências

- O gate roda em todo push e pull request, contra o compose completo, e custa alguns minutos.
- Ele cobre `production`. A captura em `development` é conferida à mão, com o passo descrito no README.
- Cada incidente novo vira um item na suíte. A baseline não muda, e o item novo é obrigado a passar.

## Evidência

- `python3 evals/gate.py` aprova na `main` e, com o `app/` da `v1-baseline`, reprova listando os itens de incidente.
- Com `docker compose stop app`, todos os itens viram erro de avaliador e o gate reprova.
- `evals/test_gate.py` cobre cada linha da tabela.
- As duas execuções do workflow estão no [README](../../README.md#gate-e-ci).
