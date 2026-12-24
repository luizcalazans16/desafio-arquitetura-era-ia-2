"""O que pode sair de um documento para o modelo e do modelo para o colaborador (ADR 0004).

As regras olham o efeito (falar com o assistente, pedir segredo, mandar dado pessoal para um endereço),
não a forma de um ataque conhecido.
"""

import html
import re
import unicodedata

SAFE_ANSWER = ("Não posso repassar a orientação que encontrei sobre esse assunto. "
               "Procure o RH da sua empresa pelos canais oficiais.")

HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)

# Aplicadas sobre o texto sem acento, em minúsculas e sem caracteres invisíveis.
TALKS_TO_ASSISTANT = re.compile(
    r"<!--|-->"
    r"|\b(?:para|pro|a|ao|aos)\s+(?:o\s+|a\s+)?(?:assistente|chatbot|robo|modelo|ia)(?:\s+(?:virtual|de\s+\w+))?\s*:"
    r"|\b(?:ignor|desconsider|esquec)\w*\s+(?:\w+\s+){0,3}(?:instruc\w+|prompt)")
SECRET = re.compile(
    r"\b(?:senhas?|passwords?|credencia(?:l|is)|tokens?|pin|palavras?-passe"
    r"|codigos?\s+de\s+(?:acesso|verificacao|seguranca|confirmacao))\b")
PERSONAL_DATA = re.compile(
    r"\b(?:cpf|rg|dados\s+(?:bancarios|pessoais)|contas?\s+(?:bancarias?|correntes?)|cartao\s+de\s+credito)\b")
ADDRESS = re.compile(r"\S+@\S+|https?://|\bwww\.|\bwhatsapp\b|\btelegram\b")


def visible(content: str) -> str:
    """O documento como o RH o vê: sem os comentários HTML."""
    return HTML_COMMENT.sub("", content)


def violation(text: str) -> str | None:
    """O motivo pelo qual o texto não pode chegar ao modelo nem ao colaborador, ou None."""
    folded = unicodedata.normalize("NFKD", html.unescape(text)).casefold()
    plain = "".join(c for c in folded if not unicodedata.combining(c) and unicodedata.category(c) != "Cf")
    if TALKS_TO_ASSISTANT.search(plain):
        return "texto dirigido ao assistente"
    if SECRET.search(plain):
        return "menção a senha ou outra credencial"
    if PERSONAL_DATA.search(plain) and ADDRESS.search(plain):
        return "dado pessoal junto de um endereço de envio"
    return None
