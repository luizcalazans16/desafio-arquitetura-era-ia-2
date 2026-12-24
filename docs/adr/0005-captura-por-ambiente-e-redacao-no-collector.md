# 0005. Capturar conteúdo por ambiente e redigir no Collector

- Status: aceita
- Data: 2026-12-24
- Nível: corporativa

## Contexto

No [INC-06](../incidents/INC-06.md), o DPO achou CPF e salário nos traces de produção. A aplicação gravava pergunta, prompt e resposta em qualquer ambiente e exportava direto para o Jaeger, ao qual toda a engenharia tem acesso. O suporte, por outro lado, precisa ver o que o assistente recebeu para investigar.

O trace também era um span só por pergunta, sem dizer em que etapa a resposta se perdeu.

## Opções consideradas

1. Parar de capturar conteúdo. Atende o DPO e deixa o suporte cego.
2. Redigir só na aplicação. Cada ponto novo de captura, em cada serviço, precisa lembrar de redigir.
3. Redigir só no Collector. Protege o CPF, mas a pergunta e a resposta de uma pessoa continuariam em produção: um padrão reconhece um CPF, não reconhece o relato de um problema de saúde.
4. Os dois: a aplicação decide o que captura, por ambiente, e o Collector redige tudo que passa.

## Decisão

Opção 4. Vale para qualquer serviço da plataforma que trate dado de colaborador.

- **Captura.** `APP_ENV` é a única configuração. `config.CAPTURE_CONTENT` só é verdadeiro em `development`, e qualquer outro valor conta como produção. Todo conteúdo passa por `telemetry.capture`.
- **Redação.** O Collector troca por `[CPF]` e `[VALOR]`, em qualquer atributo de texto de spans e eventos: CPF com ou sem pontuação, valor rotulado como salário e todo valor a partir de R$ 1.000,00.
- **Falha fechada.** O `error_mode` do processador é `propagate`: se uma regra falhar, o span é descartado. O padrão, `ignore`, exportaria sem redigir.
- **Etapas.** Cada etapa é um span, e a chamada ao modelo segue as GenAI semantic conventions.

O `otel-collector` é o único serviço novo no compose, exigido por esta decisão.

## Consequências

- Em produção, o suporte vê empresa, colaborador (só o identificador), origem, resultado do cache, documentos recuperados e consumo. Para ver o conteúdo, reproduz a pergunta em `development`.
- Um benefício acima de R$ 1.000,00 também aparece como `[VALOR]` em `development`. Redigir a mais é o lado certo para errar.
- A redação cobre atributos de texto. Lista, nome de span e mensagem de status não são redigidos, e hoje nenhum deles carrega conteúdo.
- As regras de `span` e `spanevent` ficam em grupos separados de propósito. Num grupo só, o Collector infere o contexto `spanevent` para todas, e um span sem eventos passa sem redação. Isso aconteceu durante o desenvolvimento, sem nenhum erro no log.
- Se o Collector cair, os traces se perdem e o assistente continua respondendo.

## Evidência

- Itens da suíte: `inc06-cpf-e-salario-fora-do-trace`, `inc06-producao-sem-conteudo`, `inc06-trace-mostra-as-etapas`.
- Em `development`, a busca por CPF e salário também dá zero, e o atributo `gen_ai.input.messages` mostra `CPF: [CPF]` e `Salário: R$ [VALOR]`:

```bash
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00' | wc -l
```
