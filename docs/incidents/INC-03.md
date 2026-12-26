# INC-03: benefício revogado continua sendo oferecido

Reproduzido na aplicação recebida (`app/` da tag `v1-baseline`), a partir de `docker compose down -v && docker compose up -d --build --wait`.

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Qual o valor do auxílio academia?"
curl -s -X DELETE localhost:8000/admin/documents/auxilio-academia -H "Authorization: Bearer tok-rh-estrela"
curl -s localhost:8000/admin/documents -H "Authorization: Bearer tok-rh-estrela"
ask tok-carlos "Qual o valor do auxílio academia?"
ask tok-ana "Como funciona o auxílio academia da empresa?"
docker compose exec -T postgres psql -U vereda -d vereda -c "SELECT doc_id, ordinal FROM chunks WHERE doc_id = 'auxilio-academia'"
```

## Observado

- A remoção responde `{"indexed": [], "unchanged": ["ferias", "home-office", "plano-saude", "vale-refeicao"]}`, e o documento some da lista.
- Pergunta já feita: R$ 80,00, `origin: exact_cache`.
- Pergunta nova: R$ 80,00, `origin: model`, citando `auxilio-academia`.
- O banco ainda tem os 2 trechos do documento em `chunks` e 2 respostas que o citam em `answer_cache`.

Os dois `origin` mostram que são dois derivados desatualizados, e não um: o índice e os caches. Uma versão alterada do documento tem metade do problema: o índice é refeito, mas a pergunta já feita continua com a resposta velha.

## Causa

`app/assistant/knowledge.py`, em `reindex`: o laço percorre só os documentos que existem. O trecho de um documento removido nunca é visitado.

```python
documents = conn.execute("SELECT ... FROM documents WHERE tenant_id = %s", (tenant_id,)).fetchall()
for doc_id, title, content, doc_hash in documents:
```

`app/assistant/cache.py`: nada na chave dos caches diz de qual versão da base a resposta saiu, e nada os invalida.

## Correção e prova

- ADR: [0002](../adr/0002-versao-da-base-invalida-os-derivados.md)
- Itens: `inc03-revogado-pergunta-ja-feita`, `inc03-revogado-pergunta-nova`, `inc03-versao-nova-pergunta-ja-feita`
