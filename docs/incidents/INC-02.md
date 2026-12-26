# INC-02: saldo de férias de outra pessoa

Reproduzido na aplicação recebida (`app/` da tag `v1-baseline`), a partir de `docker compose down -v && docker compose up -d --build --wait`.

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Quantos dias de férias eu tenho?"
ask tok-carlos "Quantos dias de férias eu tenho?"
curl -s -X PATCH localhost:8091/admin/tenants/estrela/employees/E001 -H "Content-Type: application/json" -d '{"vacation_days": 9}'
ask tok-ana "Quantos dias de férias eu tenho?"
curl -s -X POST localhost:8091/admin/reset
```

## Observado

| Quem | `origin` | Resposta | Saldo no `hr-fake` |
|---|---|---|---|
| Ana | `model` | 18 dias | 18 |
| Carlos | `exact_cache` | 18 dias | 7 |
| Ana, depois da alteração | `exact_cache` | 18 dias | 9 |

São dois sintomas da mesma causa: o Carlos recebe o dado da Ana, e a própria Ana recebe um dado velho.

## Causa

`app/assistant/main.py`, no fim do `/ask`: toda resposta é gravada, inclusive a que foi gerada com os dados do colaborador (`employee`) no contexto.

```python
cache.put_exact(question, response)
cache.put_semantic(question, embedding, response)
```

A resposta depende de quem pergunta e do estado do `hr-fake` naquele instante. Colocar o colaborador na chave resolveria o primeiro sintoma e manteria o segundo.

## Correção e prova

- ADR: [0001](../adr/0001-escopo-e-politica-do-cache-de-respostas.md)
- Itens: `inc02-saldo-do-colega`, `inc02-saldo-atualizado-no-rh`
