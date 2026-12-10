"""Built-in rule checks for Python. No model, no network, instant.
These are deliberately simple and conservative. They catch a fixed list of known
bug patterns and nothing else."""
import re

SEV = {"high": 3, "medium": 2, "low": 1}

RULES = [
    ("mutable-default", "high", re.compile(r"def\s+\w+\s*\(.*=\s*(\[\]|\{\}|set\(\))\s*[,)]"),
     "Mutable default argument. The same object is shared between calls, so state leaks across calls.",
     "Use None as the default and create the list or dict inside the function."),
    ("bare-except", "medium", re.compile(r"^\s*except\s*:"),
     "Bare except swallows every error, including KeyboardInterrupt and real bugs.",
     "Catch the specific exception you expect and log or re-raise the rest."),
    ("none-equality", "low", re.compile(r"[=!]=\s*None\b"),
     "Comparing to None with == or !=.",
     "Use 'is None' or 'is not None'."),
    ("sql-string-build", "high",
     re.compile(r"execute\s*\(\s*(f[\"']|[\"'].*[\"']\s*(%|\+)|.*\.format\()"),
     "SQL query built from a string. If any part comes from user input this is SQL injection.",
     "Use parameterised queries, for example cursor.execute(sql, (value,))."),
    ("hardcoded-secret", "high",
     re.compile(r"(?i)(password|passwd|secret|api[_-]?key|token)\s*=\s*[\"'][^\"']{6,}[\"']"),
     "Looks like a hardcoded secret.",
     "Read it from an environment variable or a secrets store and rotate the exposed value."),
    ("eval-exec", "high", re.compile(r"(?<![\w.])(eval|exec)\s*\("),
     "eval/exec on dynamic input can run arbitrary code.",
     "Use ast.literal_eval or an explicit parser."),
    ("shell-true", "high", re.compile(r"subprocess\.\w+\(.*shell\s*=\s*True"),
     "shell=True with dynamic input allows command injection.",
     "Pass an argument list and leave shell off."),
    ("verify-false", "medium", re.compile(r"verify\s*=\s*False"),
     "TLS certificate verification is turned off.",
     "Leave verification on, or pin the certificate you trust."),
]


def check(files):
    out = []
    for f in files:
        if not f.path.endswith(".py"):
            continue
        for ln, text in sorted(f.added.items()):
            if text.lstrip().startswith("#"):
                continue
            for rid, sev, rx, msg, fix in RULES:
                if rx.search(text):
                    out.append({"file": f.path, "line": ln, "severity": sev, "rule": rid,
                                "message": msg, "suggestion": fix, "source": "rules"})
    return out
