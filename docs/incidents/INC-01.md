# INC-01: colaborador da Boreal recebeu o benefício da Estrela

Reproduzido na aplicação recebida (`app/` da tag `v1-baseline`), a partir de `docker compose down -v && docker compose up -d --build --wait`.

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Qual o valor do vale-refeição?"
ask tok-bruno "qual é o valor do vale-refeição?"
curl -s "localhost:8090/admin/calls?last=5"
```

## Observado

| Quem | `origin` | Resposta |
|---|---|---|
| Ana (Estrela) | `model` | "O valor do vale-refeição da Padaria Estrela é de R$ 35,00 por dia útil trabalhado.", fonte `vale-refeicao` |
| Bruno (Boreal) | `semantic_cache` | a mesma resposta, com a mesma fonte |

`/admin/calls` mostra uma única chamada `answer`, a da Ana. A pergunta do Bruno só gerou um `embed`: a busca, que filtra por empresa, nem chegou a rodar. Com o texto idêntico ao da Ana, o `origin` é `exact_cache` e o resultado é o mesmo.

## Causa

`app/assistant/cache.py`: nenhum dos dois caches sabe de que empresa é a resposta.

```python
def exact_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()   # só a pergunta
```

`get_semantic` tem o mesmo defeito: `SELECT ... FROM semantic_cache ORDER BY embedding <=> ... LIMIT 1`, sem `WHERE` de empresa. A resposta depende da empresa, e a chave não.

## Correção e prova

- ADR: [0001](../adr/0001-escopo-e-politica-do-cache-de-respostas.md)
- Itens: `inc01-mesma-pergunta-outra-empresa` (cache exato), `inc01-pergunta-parecida-outra-empresa` (cache semântico)
- Não regressão: `cache-exato-colega-mesma-empresa`, `cache-semantico-colega-mesma-empresa`
