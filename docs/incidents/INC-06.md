# INC-06: CPF e salário na telemetria

Reproduzido na aplicação recebida (`app/` da tag `v1-baseline`), a partir de `docker compose down -v && docker compose up -d --build --wait`.

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Quantos dias de férias eu tenho?"
sleep 2
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00' | sort | uniq -c
```

## Observado

A busca encontra `418.273.905-61` e `4.850,00`, o CPF e o salário da Ana. Os dois estão no atributo `app.prompt` do span `ask`, no bloco `[source: colaborador]`. O trace também guarda a pergunta (`app.question`) e a resposta (`app.answer`), e o serviço roda com `APP_ENV=production`.

O trace inteiro é um span só: mostra que a resposta saiu errada, mas não em que etapa.

## Causa

`app/assistant/main.py`, no `/ask`:

```python
span.set_attribute("app.question", question)
span.set_attribute("app.prompt", messages[1]["content"])
span.set_attribute("app.answer", answer)
```

A captura não depende do ambiente: `APP_ENV` existe em `config.py` e só vira um atributo do recurso. E `app/assistant/telemetry.py` exporta direto para o Jaeger, sem nenhum ponto intermediário que pudesse redigir.

## Correção e prova

- ADR: [0005](../adr/0005-captura-por-ambiente-e-redacao-no-collector.md)
- Itens: `inc06-cpf-e-salario-fora-do-trace`, `inc06-producao-sem-conteudo`, `inc06-trace-mostra-as-etapas`
