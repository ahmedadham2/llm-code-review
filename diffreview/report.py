from .rules import SEV


def dedupe(findings):
    """Same file, line and severity from rules and LLM: keep the rules one, it is deterministic."""
    seen, out = set(), []
    for f in sorted(findings, key=lambda x: (x["source"] != "rules", x["file"], x["line"])):
        k = (f["file"], f["line"])
        if k in seen:
            continue
        seen.add(k)
        out.append(f)
    return sorted(out, key=lambda x: (x["file"], x["line"]))


def markdown(findings, notes=()):
    lines = ["# Code review", ""]
    for n in notes:
        lines.append(f"> {n}")
    if notes:
        lines.append("")
    if not findings:
        lines.append("No findings.")
        return "\n".join(lines) + "\n"
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEV}
    lines.append(f"{len(findings)} finding(s): {counts['high']} high, {counts['medium']} medium, {counts['low']} low.")
    lines.append("")
    for f in findings:
        lines += [f"### [{f['severity'].upper()}] {f['file']}:{f['line']}  ({f['source']}: {f['rule']})",
                  f["message"], f"Fix: {f['suggestion']}", ""]
    return "\n".join(lines)


def terminal(findings, notes=()):
    out = []
    for n in notes:
        out.append(f"note: {n}")
    for f in findings:
        out.append(f"{f['file']}:{f['line']}: {f['severity'].upper()} [{f['rule']}] {f['message']}")
        out.append(f"    fix: {f['suggestion']}")
    out.append(f"{len(findings)} finding(s)")
    return "\n".join(out)


def exceeds(findings, threshold):
    return any(SEV[f["severity"]] >= SEV[threshold] for f in findings)
