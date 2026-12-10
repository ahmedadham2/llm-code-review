import argparse
import json
import subprocess
import sys
import urllib.error

from . import diff as difflib_, llm, report, rules


def get_diff(a):
    if a.diff_file:
        return sys.stdin.read() if a.diff_file == "-" else open(a.diff_file).read()
    r = subprocess.run(["git", "diff", "--unified=3", f"{a.base}...HEAD"], capture_output=True, text=True)
    if r.returncode != 0:
        r = subprocess.run(["git", "diff", "--unified=3", a.base, "HEAD"], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git diff failed: {r.stderr.strip()}")
    return r.stdout


def main(argv=None):
    p = argparse.ArgumentParser(prog="diffreview", description="Review a diff for bugs. Local model by default.")
    p.add_argument("--base", default="main", help="base branch or commit to diff against (default main)")
    p.add_argument("--diff-file", help="read a unified diff from this file, or - for stdin")
    p.add_argument("--provider", choices=["ollama", "openai", "rules"], default="ollama",
                   help="ollama (local, default), openai (any OpenAI-compatible API), rules (no model)")
    p.add_argument("--model", help="model name (default qwen2.5-coder:7b for ollama, gpt-4o-mini for openai)")
    p.add_argument("--no-rules", action="store_true", help="skip the built-in rule checks")
    p.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    p.add_argument("--fail-on", choices=["high", "medium", "low", "never"], default="high",
                   help="exit code 1 if a finding at or above this severity exists (default high)")
    a = p.parse_args(argv)

    files = difflib_.parse(get_diff(a))
    notes, findings = [], []
    if not files:
        notes.append("No added lines in the diff.")
    if not a.no_rules:
        findings += rules.check(files)
    if a.provider != "rules" and files:
        model = a.model or ("qwen2.5-coder:7b" if a.provider == "ollama" else "gpt-4o-mini")
        try:
            findings += llm.review(files, a.provider, model)
            notes.append(f"LLM pass: {a.provider}/{model}")
        except (urllib.error.URLError, OSError, KeyError) as e:
            notes.append(f"LLM pass skipped ({a.provider} not reachable or not configured: {e}). "
                         "Showing built-in rule findings only.")
    findings = report.dedupe(findings)
    if a.format == "json":
        print(json.dumps({"notes": notes, "findings": findings}, indent=2))
    elif a.format == "markdown":
        print(report.markdown(findings, notes))
    else:
        print(report.terminal(findings, notes))
    if a.fail_on != "never" and report.exceeds(findings, a.fail_on):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
