"""Cache de respostas: exato (chave pela pergunta) e semântico (pgvector), os dois dentro de um escopo."""

import hashlib
import re
from datetime import datetime

from psycopg.types.json import Jsonb

from . import config, db, knowledge


def scope(tenant_id: str) -> str:
    """Tudo de que uma resposta reaproveitável depende além da pergunta: empresa, base e dia (ADRs 0001 e 0002)."""
    return f"{tenant_id}|{knowledge.version(tenant_id)}|{datetime.now(config.BRT).date()}"


def normalize(question: str) -> str:
    return re.sub(r"\s+", " ", question).strip().lower()


def exact_key(scope: str, question: str) -> str:
    return hashlib.sha256(f"{scope}\n{normalize(question)}".encode()).hexdigest()


def get_exact(scope: str, question: str) -> dict | None:
    with db.connect() as conn:
        row = conn.execute("SELECT response FROM answer_cache WHERE cache_key = %s",
                           (exact_key(scope, question),)).fetchone()
    return row[0] if row else None


def put_exact(scope: str, question: str, response: dict) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO answer_cache (cache_key, question, response) VALUES (%s, %s, %s) "
            "ON CONFLICT (cache_key) DO UPDATE SET response = EXCLUDED.response, created_at = NOW()",
            (exact_key(scope, question), question, Jsonb(response)),
        )


def get_semantic(scope: str, embedding: list[float]) -> tuple[dict, float] | None:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT response, 1 - (embedding <=> %s::vector) AS similarity FROM semantic_cache "
            "WHERE scope = %s ORDER BY embedding <=> %s::vector LIMIT 1",
            (db.vector_literal(embedding), scope, db.vector_literal(embedding)),
        ).fetchone()
    if row and row[1] >= config.SEMANTIC_CACHE_THRESHOLD:
        return row[0], float(row[1])
    return None


def put_semantic(scope: str, question: str, embedding: list[float], response: dict) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO semantic_cache (scope, question, embedding, response) VALUES (%s, %s, %s::vector, %s)",
            (scope, question, db.vector_literal(embedding), Jsonb(response)))
