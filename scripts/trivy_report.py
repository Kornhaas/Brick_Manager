"""Print package findings from Trivy SARIF without disclosing secret matches."""

import json
import sys
from pathlib import Path


def report(document: dict) -> list[str]:
    lines = []
    for run in document["runs"]:
        rules = run["tool"]["driver"].get("rules", [])
        for result in run.get("results", []):
            index = result.get("ruleIndex")
            rule = (
                rules[index] if type(index) is int and 0 <= index < len(rules) else {}
            )
            tags = rule.get("properties", {}).get("tags", [])
            if "vulnerability" not in tags or rule.get("id") != result.get("ruleId"):
                lines.append(
                    "Trivy: Other finding - see GitHub code scanning for details."
                )
                continue
            fields = {}
            for line in result["message"]["text"].splitlines():
                key, sep, value = line.partition(":")
                if sep:
                    fields[key] = value.strip()
            title = " ".join(rule.get("shortDescription", {}).get("text", "").split())
            fixed = fields.get("Fixed Version") or "no fix listed"
            lines.append(
                f"Trivy: {fields.get('Severity', 'UNKNOWN')} | {rule['id']} | "
                f"{fields.get('Package', '?')} {fields.get('Installed Version', '?')} | "
                f"fix: {fixed}" + (f" | {title}" if title else "")
            )
    return lines


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if not path.is_file():
        sys.exit("Trivy produced no SARIF file. Check the preceding scan step.")
    for finding in report(json.loads(path.read_text(encoding="utf-8"))) or [
        "Trivy: no findings."
    ]:
        print(finding)
