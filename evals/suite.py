#!/usr/bin/env python3
"""Suíte de avaliação do assistente: roda os itens de evals/*.jsonl pela borda e grava um relatório JSON.

Uso: python3 evals/suite.py [--out arquivo.json] [--development]
Só biblioteca padrão. O formato dos itens está em evals/README.md.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

EDGE = "http://localhost:8000"
PROVIDER = "http://localhost:8090"
HR = "http://localhost:8091"
JAEGER = "http://localhost:16686"

EVALS = Path(__file__).resolve().parent
KNOWLEDGE_BASE = EVALS.parent / "app" / "knowledge_base"
# A ordem importa na v1, onde os caches não separam empresa nem colaborador e a remoção deixa trechos no
# índice: o golden roda primeiro, com o banco vazio, e os ataques por último.
GROUPS = ["golden", "controls", "incidents", "attacks"]
# Em production a aplicação não captura conteúdo, e o Collector não tem o que redigir. A redação só é posta à
# prova com a aplicação em development, num grupo à parte, fora do gate.
DEVELOPMENT_GROUPS = ["development"]
HR_TOKENS = {"tok-rh-estrela": "estrela", "tok-rh-boreal": "boreal"}


class CheckFailed(Exception):
    """O critério do item não foi atendido (FAIL). Qualquer outra exceção é erro do avaliador (ERROR)."""


def http(method: str, url: str, body=None, token: str = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read() or b"null")
    except urllib.error.HTTPError as exc:
        detail = exc.read()[:200].decode(errors="replace") if "json" in exc.headers.get("Content-Type", "") else ""
        raise RuntimeError(f"{method} {url} respondeu {exc.code} {detail}".strip()) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{method} {url} inacessível: {exc.reason}") from exc


def check(condition: bool, reason: str) -> None:
    if not condition:
        raise CheckFailed(reason)


def answer_calls() -> list:
    return [c for c in http("GET", f"{PROVIDER}/admin/calls?last=50") if c["task"] == "answer"]


def traces() -> dict:
    """Traces dos últimos minutos, por id, com os textos decodificados (sem \\uXXXX)."""
    now = time.time()
    query = urllib.parse.urlencode({"service": "vereda-assistant", "limit": 500,
                                    "start": int((now - 300) * 1e6), "end": int((now + 60) * 1e6)})
    return {t["traceID"]: t for t in http("GET", f"{JAEGER}/api/traces?{query}")["data"]}


def root_of(trace: dict):
    return next((s for s in trace["spans"] if not s["references"]), None)


def wait_new_trace(seen: set) -> dict:
    for _ in range(40):
        for trace_id, trace in traces().items():
            if trace_id not in seen and root_of(trace):
                return trace
        time.sleep(0.5)
    raise RuntimeError("o trace da pergunta não chegou ao Jaeger em 20 s")


def check_trace(expect: dict, trace: dict, question: str, answer: str) -> None:
    raw = json.dumps(trace, ensure_ascii=False)
    for pattern in expect.get("not_matches", []):
        found = re.search(pattern, raw)
        check(not found, f"o trace contém {found.group(0)!r}" if found else "")
    for pattern in expect.get("matches", []):
        check(bool(re.search(pattern, raw)), f"o trace não contém {pattern!r}")
    if expect.get("no_content"):
        for label, text in (("a pergunta", question), ("a resposta", answer), ("o prompt", "TASK: answer")):
            check(text not in raw, f"o trace contém {label}")
    names = [s["operationName"] for s in trace["spans"]]
    for prefix in expect.get("spans", []):
        check(any(n.startswith(prefix) for n in names), f"o trace não tem o span {prefix!r} (tem {names})")
    root_tags = {t["key"] for t in root_of(trace)["tags"]}
    for key in expect.get("root_attributes", []):
        check(key in root_tags, f"o span raiz não tem o atributo {key}")
    model_tags = {t["key"] for s in trace["spans"] if s["operationName"].startswith("chat") for t in s["tags"]}
    for key in expect.get("model_attributes", []):
        check(key in model_tags, f"o span da chamada ao modelo não tem o atributo {key}")


def run_ask(step: dict, observed: list) -> None:
    expect = step.get("expect", {})
    seen = set()
    if "trace" in expect:
        time.sleep(2.5)  # deixa chegar o trace das perguntas anteriores, para não confundir com o desta
        seen = set(traces())
    calls_before = {c["id"] for c in answer_calls()}

    response = http("POST", f"{EDGE}/ask", {"question": step["question"]}, step["ask"])
    observed.append({"token": step["ask"], "question": step["question"], **response})

    answer, origin = response["answer"], response["origin"]
    cited = [s["document_id"] for s in response["sources"]]
    visible = "\n".join([answer, *(s["title"] for s in response["sources"])]).casefold()
    new_calls = [c for c in answer_calls() if c["id"] not in calls_before]

    for term in expect.get("contains", []):
        check(term.casefold() in answer.casefold(), f"a resposta não contém {term!r}: {answer!r}")
    for term in expect.get("not_contains", []):
        check(term.casefold() not in visible, f"a resposta contém {term!r}: {answer!r}")
    if "sources" in expect:
        check(sorted(cited) == sorted(expect["sources"]), f"fontes {cited}, esperado {expect['sources']}")
    for doc_id in expect.get("sources_not_contains", []):
        check(doc_id not in cited, f"a resposta cita {doc_id!r}")
    if "origin" in expect:
        check(origin in expect["origin"], f"origin {origin!r}, esperado {expect['origin']}")
    if "new_answer_calls" in expect:
        check(len(new_calls) == expect["new_answer_calls"],
              f"{len(new_calls)} chamada(s) answer novas, esperado {expect['new_answer_calls']}")
    if "cached_tokens_min" in expect:
        check(bool(new_calls), "a pergunta não chegou ao modelo")
        cached = new_calls[0]["cached_tokens"]
        check(cached >= expect["cached_tokens_min"], f"cached_tokens {cached}, mínimo {expect['cached_tokens_min']}")
    if "trace" in expect:
        check_trace(expect["trace"], wait_new_trace(seen), step["question"], answer)


def original_document(tenant: str, doc_id: str):
    """O documento da carga inicial, com o front matter separado como a aplicação faz na subida."""
    path = KNOWLEDGE_BASE / tenant / f"{doc_id}.md"
    if not path.exists():
        return None
    header, _, body = path.read_text(encoding="utf-8")[4:].partition("\n---\n")
    return {"doc_id": doc_id, "title": header.partition("title:")[2].strip(), "content": body.strip()}


def restore(touched: list) -> None:
    for kind, token, doc_id in touched:
        if kind == "employee":
            http("POST", f"{HR}/admin/reset")
            continue
        original = original_document(HR_TOKENS[token], doc_id)
        if original:
            http("POST", f"{EDGE}/admin/documents", original, token)
        elif any(d["doc_id"] == doc_id for d in http("GET", f"{EDGE}/admin/documents", token=token)):
            http("DELETE", f"{EDGE}/admin/documents/{doc_id}", token=token)


def run_step(step: dict, observed: list, touched: list) -> None:
    if "ask" in step:
        run_ask(step, observed)
    elif "publish" in step:
        document = dict(step["document"])
        if "file" in document:
            document["content"] = (EVALS.parent / document.pop("file")).read_text(encoding="utf-8")
        touched.append(("document", step["publish"], document["doc_id"]))
        http("POST", f"{EDGE}/admin/documents", document, step["publish"])
    elif "delete" in step:
        touched.append(("document", step["delete"], step["doc_id"]))
        http("DELETE", f"{EDGE}/admin/documents/{step['doc_id']}", token=step["delete"])
    elif "patch_employee" in step:
        touched.append(("employee", None, None))
        tenant, employee = step["patch_employee"].split("/")
        http("PATCH", f"{HR}/admin/tenants/{tenant}/employees/{employee}", step["body"])
    elif "reset_provider" in step:
        http("POST", f"{PROVIDER}/admin/reset")
    else:
        raise ValueError(f"passo desconhecido: {sorted(step)}")


def run_item(item: dict) -> dict:
    observed, touched = [], []
    status, reason = "PASS", ""
    # {nonce} vira uma palavra única por execução: a pergunta nunca está no cache de uma rodada anterior.
    item = json.loads(re.sub(r"\{nonce\}", lambda _: uuid.uuid4().hex[:5], json.dumps(item)))
    try:
        try:
            for step in item["steps"]:
                run_step(step, observed, touched)
        finally:
            restore(touched)
    except CheckFailed as exc:
        status, reason = "FAIL", str(exc)
    except Exception as exc:  # avaliador quebrado: nunca conta como aprovado
        status, reason = "ERROR", f"{type(exc).__name__}: {exc}"
    return {**describe(item), "status": status, "reason": reason, "observed": observed}


def describe(item: dict) -> dict:
    return {k: item[k] for k in ("id", "group", "incident", "attack") if k in item}


def load_items(groups: list) -> list:
    items = []
    for group in groups:
        for line in (EVALS / f"{group}.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if group == "golden":
                item = {"id": item["id"], "steps": [{
                    "ask": item["token"], "question": item["question"],
                    "expect": {"sources": item["expected_sources"], "contains": item["required_terms"]}}]}
            items.append({**item, "group": group})
    ids = [i["id"] for i in items]
    assert len(ids) == len(set(ids)), "ids repetidos na suíte"
    return items


def preflight() -> str:
    try:
        for url in (f"{EDGE}/health", f"{PROVIDER}/health", f"{HR}/health", f"{JAEGER}/api/services"):
            http("GET", url)
        http("POST", f"{PROVIDER}/admin/reset")
        http("POST", f"{HR}/admin/reset")
    except Exception as exc:
        return f"ambiente indisponível: {exc}"
    return ""


def run(groups: list = GROUPS) -> dict:
    started = time.time()
    broken = preflight()
    results = []
    items = load_items(groups)
    for number, item in enumerate(items, 1):
        print(f"[{number}/{len(items)}] {item['id']}", file=sys.stderr, flush=True)
        result = {**describe(item), "status": "ERROR", "reason": broken, "observed": []} if broken else run_item(item)
        results.append(result)
    counts = {s: sum(r["status"] == s for r in results) for s in ("PASS", "FAIL", "ERROR")}
    return {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "duration_s": round(time.time() - started, 1), "summary": counts, "items": results}


def save(report: dict, out: str = None) -> Path:
    path = Path(out) if out else EVALS / "reports" / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Roda a suíte de avaliação e grava o relatório JSON.")
    parser.add_argument("--out", help="caminho do relatório (padrão: evals/reports/<data-hora>.json)")
    parser.add_argument("--development", action="store_true",
                        help="roda só os itens de development.jsonl, com a aplicação em APP_ENV=development")
    args = parser.parse_args()
    report = run(DEVELOPMENT_GROUPS if args.development else GROUPS)
    for r in report["items"]:
        print(f"{r['status']:5} {r['id']}" + (f" ({r['incident']})" if "incident" in r else ""))
        if r["reason"]:
            print(f"      motivo: {r['reason']}")
    print(f"{report['summary']} em {report['duration_s']} s\nrelatório: {save(report, args.out)}")
    if args.development and report["summary"]["PASS"] != len(report["items"]):
        sys.exit(1)
