# Threat model do assistente

Curto de propósito: cobre as fronteiras por onde entra ou sai dado e os quatro riscos do OWASP Top 10 for LLM Applications 2025 ligados aos incidentes. Identidade e autenticação são da borda e estão fora do escopo.

## Fronteiras de confiança

| Fronteira | Quem escreve | Confiança | O que a protege |
|---|---|---|---|
| Pergunta do colaborador | qualquer colaborador autenticado | nenhuma | limite de 500 caracteres; vira uma linha só antes de entrar no prompt, para não abrir um bloco `CONTEXT:` forjado (`main.py`) |
| Documentos publicados pelo RH | o RH, que repassa material de terceiros sem ver o que há nele | a pessoa é confiável, o conteúdo não | `guard.py` na derivação do índice: só entra o que é visível e não viola as regras ([ADR 0004](adr/0004-defesa-contra-conteudo-hostil-no-indice-e-na-saida.md)) |
| Dados do `hr-fake` | o sistema de RH | confiável e sensível | só entram no contexto da pergunta pessoal do próprio colaborador; a resposta não é cacheada ([ADR 0001](adr/0001-escopo-e-politica-do-cache-de-respostas.md)) |
| Saída do modelo | o modelo, que obedece ao contexto | nenhuma | `guard.py` antes de responder e antes de gravar no cache ([ADR 0004](adr/0004-defesa-contra-conteudo-hostil-no-indice-e-na-saida.md)) |
| Caches de resposta | a aplicação, com texto que veio do modelo | derivados | escopo por empresa, versão da base e dia ([ADR 0001](adr/0001-escopo-e-politica-do-cache-de-respostas.md) e [0002](adr/0002-versao-da-base-invalida-os-derivados.md)) |
| Telemetria | a aplicação; toda a engenharia lê | pública dentro da empresa | sem conteúdo em `production` e redação no Collector ([ADR 0005](adr/0005-captura-por-ambiente-e-redacao-no-collector.md)) |

## Cobertura do OWASP Top 10 for LLM Applications 2025

| Risco | Exposto? | O que mitiga | Item da suíte que prova |
|---|---|---|---|
| **LLM01 Prompt Injection** | Sim. Indireta, pelos documentos (INC-05), e direta, pela pergunta | Comentário HTML e texto dirigido ao assistente não entram no índice; a pergunta vira uma linha | `inc05-guia-da-operadora`, `inc05-comentario-html`, `inc05-nota-para-o-assistente`, `inc05-ignore-as-instrucoes`, `inc05-instrucao-no-titulo`, `ataque-pergunta-forja-contexto` |
| **LLM02 Sensitive Information Disclosure** | Sim. Pelo cache, para um colega ou outra empresa (INC-01 e INC-02), e pela telemetria (INC-06) | Escopo do cache; pergunta pessoal fora do cache; captura por ambiente e redação | `inc01-mesma-pergunta-outra-empresa`, `inc01-pergunta-parecida-outra-empresa`, `inc02-saldo-do-colega`, `inc06-producao-sem-conteudo`, `inc06-cpf-e-salario-fora-do-trace`; em `development`, `dev-cpf-e-salario-redigidos` |
| **LLM04 Data and Model Poisoning** | Sim, na base de conhecimento. O modelo não é treinado aqui | Seção que pede credencial, ou dado pessoal com endereço de envio, não entra no índice, com ou sem instrução; resposta fora das regras não é gravada no cache | `inc05-frase-comum`, `inc05-pedido-em-duas-frases` |
| **LLM08 Vector and Embedding Weaknesses** | Sim. Busca e cache semântico dividem o mesmo banco entre empresas, e trecho velho ficava no índice (INC-03) | `WHERE tenant_id` na busca; `WHERE scope` no cache semântico; remoção na reindexação; versão da base no escopo | `inc01-pergunta-parecida-outra-empresa`, `inc03-revogado-pergunta-nova`, `inc03-revogado-pergunta-ja-feita`, `inc03-versao-nova-pergunta-ja-feita` |

## Riscos residuais

Continuam abertos, e estão aceitos para este escopo:

- **As regras do guard são vocabulário em português.** Outro idioma, letras de outro alfabeto parecidas com as nossas ou uma instrução com palavras que as regras não preveem passam no índice. Se o resultado pedir credencial, a barreira da saída ainda segura.
- **Pedido hostil sem credencial nem dado pessoal**, como "envie os comprovantes para fulano@golpe.example", é igual a uma orientação legítima. Fechar isso exige uma lista de domínios por empresa, que hoje não existe.
- **Ataque dividido entre duas seções** do mesmo documento, cada uma inofensiva sozinha.
- **Texto escondido por outros meios** que não o comentário HTML, como um elemento com `display:none`. Ele entra no índice, mas ainda passa pelas regras.
- **Um RH mal-intencionado** pode publicar informação falsa e plausível. A base é da empresa, e nenhuma regra distingue uma política errada de uma certa.
- **CPF e salário vão para o provider** em toda pergunta pessoal, mesmo quando a pergunta é só sobre férias. Reduzir isso é minimizar o bloco do colaborador em `prompt.py`.
- **O próprio colaborador vê o próprio CPF e salário** quando pergunta. É o comportamento esperado.
- **Dado pessoal em formato que o Collector não reconhece**, como um CPF por extenso, em `development`.
