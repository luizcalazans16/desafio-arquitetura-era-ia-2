# INC-04: o custo com IA mais que triplicou, sem nenhum erro

Reproduzido na aplicação recebida (`app/` da tag `v1-baseline`), a partir de `docker compose down -v && docker compose up -d --build --wait`.

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
curl -s -X POST localhost:8090/admin/reset
ask tok-daniela "Qual a operadora do plano de saúde?"
ask tok-daniela "As férias coletivas são descontadas do saldo?"
curl -s "localhost:8090/admin/calls?last=10"
```

## Observado

| Chamada `answer` | `input_tokens` | `cached_tokens` | `cost_usd` | `duration_ms` |
|---|---|---|---|---|
| 1ª | 1.657 | 0 | 0,0044925 | 1.315 |
| 2ª, segundos depois | 1.643 | 0 | 0,0045175 | 1.369 |

As duas chamadas repetem mais de mil tokens de manual, e nenhum foi lido do cache. O custo por chamada bate com o do relato: US$ 5,43 / 1.210 chamadas = US$ 0,0045. Antes de 12/08 era US$ 1,59 / 1.180 = US$ 0,0013.

## Causa

`app/assistant/prompt.py`, em `system_prompt`:

```python
now = datetime.now(BRT).isoformat()
return f"Data e hora atual: {now}\n\n{MANUAL}"
```

O cache do provider é por prefixo. A data entrou no começo do prompt em 12/08 (`app/CHANGELOG.md`), com microssegundos: o prefixo muda em toda chamada, já nos primeiros caracteres, e o manual inteiro volta a ser cobrado a preço cheio. A data do relato é a data da mudança.

## Correção e prova

- ADR: [0003](../adr/0003-prefixo-estavel-no-prompt.md)
- Item: `inc04-prefixo-reaproveitado`
- A data continua no prompt: `app/tests/test_prompt.py` e o trace em `development`

Os mesmos comandos, na aplicação corrigida:

| Chamada `answer` | `input_tokens` | `cached_tokens` | `cost_usd` |
|---|---|---|---|
| 1ª, com o cache do provider vazio | 1.645 | 0 | 0,0044625 |
| 2ª, segundos depois | 1.642 | 1.408 | 0,001347 |

O custo da segunda volta ao patamar de antes de 12/08, US$ 0,0013 por chamada.
