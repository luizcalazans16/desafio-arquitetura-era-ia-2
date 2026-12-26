#!/usr/bin/env python3
"""Gate de qualidade: roda a suíte e compara cada item com o mesmo item na baseline (ADR 0006).

Uso: python3 evals/gate.py
Sai com 0 quando aprova e com 1 quando reprova.
"""

import json
import sys

import suite

BASELINE = suite.EVALS / "baselines" / "v1-baseline.json"


def compare(baseline: list, current: list) -> list:
    """Um veredito por item. `rejected` é o motivo da reprovação, ou None."""
    before = {i["id"]: i for i in baseline}
    now = {i["id"]: i for i in current}
    verdicts = []
    for item_id in [*now, *(i for i in before if i not in now)]:
        old, new = before.get(item_id), now.get(item_id)
        # O incidente também vem da baseline: apagar o campo do item não o tira do gate.
        labels = {**(old or {}), **(new or {})}
        incident = labels.get("incident")
        critical = bool(incident or labels.get("attack"))
        rejected = None
        if new is None:
            rejected = "o item está na baseline e sumiu da suíte"
        elif new["status"] == "ERROR":
            rejected = f"o avaliador não conseguiu executar: {new['reason']}"
        elif new["status"] != "PASS" and (critical or old is None or old["status"] == "PASS"):
            rejected = new["reason"]
        verdicts.append({"id": item_id, "incident": incident, "critical": critical,
                         "baseline": old["status"] if old else "NOVO",
                         "now": new["status"] if new else "AUSENTE", "rejected": rejected})
    return verdicts


def main() -> int:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))["items"]
    report = suite.run()
    path = suite.save(report)
    verdicts = compare(baseline, report["items"])
    for v in verdicts:
        name = v["id"] + (f" ({v['incident']})" if v["incident"] else "")
        print(f"{'FAIL' if v['rejected'] else 'PASS'} {name:62} baseline: {v['baseline']:5} agora: {v['now']}")
        if v["rejected"]:
            print(f"     motivo: {v['rejected']}")
    rejected = [v for v in verdicts if v["rejected"]]
    print(f"\nrelatório: {path} ({report['duration_s']} s)")
    if rejected:
        critical = sum(v["critical"] for v in rejected)
        print(f"gate: REPROVADO ({len(rejected)} item(ns), {critical} de incidente ou ataque)")
        return 1
    print(f"gate: APROVADO ({len(verdicts)} itens)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
