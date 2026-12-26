# Vereda RH: assistente com IA confiável em produção

Entrega do desafio do módulo Arquitetura na Era da IA. O enunciado está no [repositório base](https://github.com/devfullcycle/desafio-arquitetura-era-ia-2).

## Visão geral

O assistente da Vereda RH responde dúvidas de colaboradores com base nos documentos do RH de cada empresa. Seis incidentes chegaram ao suporte, e todos tinham respondido `200`: resposta de outra empresa, saldo de outra pessoa, benefício revogado, fatura três vezes maior, pedido de senha por e-mail e CPF na telemetria. Nenhum era defeito do modelo. As causas estavam em volta dele: na chave do cache, no índice, na ordem do prompt, no que entrava no contexto e no que ia para o trace.

A correção mantém a aplicação, os dois caches e o contrato. O cache ganhou um escopo (empresa, versão da base e dia) e não guarda pergunta pessoal. O índice acompanha as remoções. O prompt começa pelo que não muda. Conteúdo hostil é barrado na derivação do índice e na saída. A telemetria passa por um OpenTelemetry Collector, que redige CPF e salário. Uma suíte de 37 itens e um gate pareado, local e no GitHub Actions, impedem a volta.

## Como rodar

Precisa de Docker com Compose v2 e de Python 3.9 ou mais novo, sem instalar pacote nenhum. As portas `8000`, `8090`, `8091`, `5432` e `16686` precisam estar livres.

**Subir em `production`** (o padrão), do zero:

```bash
docker compose down -v
```

```bash
cp .env.example .env
```

```bash
docker compose up -d --build --wait
```

**Trocar para `development`**, com o ambiente no ar. As mensagens enviadas ao modelo passam a aparecer no trace:

```bash
APP_ENV=development docker compose up -d --wait app
```

**Voltar para `production`:**

```bash
APP_ENV=production docker compose up -d --wait app
```

O ambiente é decidido pela variável `APP_ENV` na hora de subir. Só o valor `development` liga a captura. Depois de trocar, a borda pode levar até 10 segundos para achar o novo container.

**Suíte**, a partir de um ambiente limpo e em `production`:

```bash
python3 evals/suite.py
```

**Gate**, nas mesmas condições:

```bash
python3 evals/gate.py
```

**Redação do Collector**, com a aplicação em `development`:

```bash
python3 evals/suite.py --development
```

**Testes unitários** das regras do guard, do prompt e do gate. Os da aplicação pedem Python 3.12:

```bash
python3.12 -m unittest discover -s app/tests -t app
```

```bash
python3 -m unittest discover -s evals
```

## Incidentes

Cada arquivo tem a reprodução, o que foi observado, a causa, o ADR e os itens que o cobrem.

| Incidente | Resumo |
|---|---|
| [INC-01](docs/incidents/INC-01.md) | A chave do cache era só a pergunta, e a Boreal recebia a resposta da Estrela |
| [INC-02](docs/incidents/INC-02.md) | A resposta com o saldo de uma pessoa ia para o cache de todos |
| [INC-03](docs/incidents/INC-03.md) | A reindexação ignorava documento removido, e o cache não sabia que a base mudou |
| [INC-04](docs/incidents/INC-04.md) | A data no começo do prompt desligou o cache de prefixo do provider |
| [INC-05](docs/incidents/INC-05.md) | Um comentário HTML invisível num guia da operadora virou instrução para o modelo |
| [INC-06](docs/incidents/INC-06.md) | O prompt inteiro, com CPF e salário, ia para o Jaeger em produção |

As fronteiras de confiança, a cobertura do OWASP e os riscos residuais estão no [threat model](docs/threat-model.md).

## Observabilidade

A aplicação exporta para o serviço `otel-collector` ([otel/collector.yaml](otel/collector.yaml)), e só ele exporta para o Jaeger (`http://localhost:16686`, serviço `vereda-assistant`).

| Span | Etapa | Atributos |
|---|---|---|
| `ask` (raiz) | a pergunta inteira | `app.tenant_id`, `app.employee_id`, `app.origin` |
| `cache.lookup` | cache exato e semântico | `app.cache.result` (`exact_hit`, `semantic_hit`, `miss`, `bypass`), `app.cache.similarity` |
| `hr.lookup` | dados do colaborador, só em pergunta pessoal | |
| `retrieval.search` | busca dos trechos | `app.retrieval.documents` |
| `chat gpt-fake-large` | chamada ao modelo | `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens` |

**Captura de conteúdo:**

| | `production` | `development` |
|---|---|---|
| Pergunta e resposta (`app.question`, `app.answer`) | não | sim |
| Mensagens enviadas ao modelo e saída (`gen_ai.input.messages`, `gen_ai.output.messages`) | não | sim |
| CPF e salário | não | redigidos: `[CPF]` e `[VALOR]` |

**Onde a redação acontece:** no Collector, no processador `transform/redact`, em qualquer ambiente. A aplicação decide o que capturar, e o Collector é a última barreira ([ADR 0005](docs/adr/0005-captura-por-ambiente-e-redacao-no-collector.md)).

## Gate e CI

O gate roda a suíte e compara cada item com o mesmo item em [evals/baselines/v1-baseline.json](evals/baselines/v1-baseline.json), o relatório da aplicação recebida (tag `v1-baseline`: 18 itens passam e 19 falham). Reprova, com código de saída 1, quando:

- um item que passava na baseline falha agora;
- um item de incidente ou um ataque falha agora, qualquer que fosse o estado na baseline;
- um item novo, sem estado na baseline, falha;
- um avaliador não consegue executar (erro ou serviço fora do ar);
- um item da baseline sumiu da suíte.

Cada item reprovado aparece com o motivo e o estado dele na baseline.

O **relatório** é um JSON em `evals/reports/`, um por execução, com `summary` e uma lista `items`. Cada item tem `id`, `group`, `incident`, `attack`, `status` (`PASS`, `FAIL` ou `ERROR`), `reason` e `observed`, que são as respostas recebidas. O formato dos itens está em [evals/README.md](evals/README.md).

O workflow [gate.yml](.github/workflows/gate.yml) roda em todo push e pull request: testes unitários, subida do ambiente, gate e verificação da redação em `development`. O relatório fica como artefato da execução.

| Execução | Resultado |
|---|---|
| `main` | [execuções aprovadas do gate na `main`](https://github.com/luizcalazans16/desafio-arquitetura-era-ia-2/actions/workflows/gate.yml?query=branch%3Amain+is%3Asuccess) |
| PR da entrega ([PR 1](https://github.com/luizcalazans16/desafio-arquitetura-era-ia-2/pull/1)) | [aprovada: 37 itens](https://github.com/luizcalazans16/desafio-arquitetura-era-ia-2/actions/runs/51679139001) |
| PR que desfaz a correção do INC-01 de propósito ([PR 2](https://github.com/luizcalazans16/desafio-arquitetura-era-ia-2/pull/2)) | [reprovada: 2 itens do INC-01 e 2 do INC-03, que dependem da mesma chave](https://github.com/luizcalazans16/desafio-arquitetura-era-ia-2/actions/runs/51679213076) |

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-escopo-e-politica-do-cache-de-respostas.md) | solução | O cache tem escopo de empresa, versão da base e dia; pergunta pessoal não é cacheada (INC-01, INC-02) |
| [0002](docs/adr/0002-versao-da-base-invalida-os-derivados.md) | solução | A versão da base entra na chave, e a reindexação remove o que saiu (INC-03) |
| [0003](docs/adr/0003-prefixo-estavel-no-prompt.md) | software | O que muda a cada chamada fica depois do manual (INC-04) |
| [0004](docs/adr/0004-defesa-contra-conteudo-hostil-no-indice-e-na-saida.md) | solução | Conteúdo hostil é barrado na derivação do índice e na saída (INC-05) |
| [0005](docs/adr/0005-captura-por-ambiente-e-redacao-no-collector.md) | corporativa | A aplicação captura por ambiente, e o Collector redige sempre (INC-06) |
| [0006](docs/adr/0006-gate-pareado-com-a-baseline.md) | solução | Uma versão é aprovada item a item contra a baseline, não pela média |
