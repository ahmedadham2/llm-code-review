"""LLM review through Ollama (local, default) or any OpenAI-compatible API.

The model is asked for JSON findings. Every finding is then checked against the
diff: a finding that points at a file or line that was not added in this diff is
dropped, so a model cannot invent locations.
"""
import json
import os
import re
import urllib.request

SYSTEM = (
    "You are a careful code reviewer. You are given the added lines of a diff, each prefixed "
    "with its line number. Report only real defects: bugs, security problems, data loss, "
    "wrong logic, missing error handling. Do not comment on style. If there is nothing wrong, "
    "return an empty list. Reply with JSON only, in this shape: "
    '{"findings":[{"file":"path","line":12,"severity":"high|medium|low",'
    '"message":"what is wrong and why","suggestion":"how to fix"}]}'
)


def build_prompt(files, max_chars=12000):
    parts, used = [], 0
    for f in files:
        block = f"FILE: {f.path}\n{f.numbered()}\n"
        if used + len(block) > max_chars:
            parts.append(f"FILE: {f.path}\n(skipped: diff too large for the context budget)\n")
            continue
        parts.append(block)
        used += len(block)
    return "\n".join(parts)


def _post(url, payload, headers=None, timeout=120):
    req = urllib.request.Request(url, json.dumps(payload).encode(),
                                 {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def call_ollama(prompt, model, host, timeout=300):
    data = _post(f"{host.rstrip('/')}/api/chat", {
        "model": model, "stream": False, "format": "json",
        "options": {"temperature": 0},
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]},
        timeout=timeout)
    return data["message"]["content"]


def call_openai(prompt, model, base_url, api_key, timeout=120):
    data = _post(f"{base_url.rstrip('/')}/chat/completions", {
        "model": model, "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]},
        headers={"Authorization": f"Bearer {api_key}"}, timeout=timeout)
    return data["choices"][0]["message"]["content"]


def parse_findings(text):
    """Pull the JSON object out of a model reply, tolerating code fences and chatter."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return []
    try:
        items = json.loads(m.group(0)).get("findings", [])
    except (ValueError, AttributeError):
        return []
    return items if isinstance(items, list) else []


def validate(items, files):
    valid = {f.path: set(f.added) for f in files}
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        path, line = it.get("file"), it.get("line")
        try:
            line = int(line)
        except (TypeError, ValueError):
            continue
        if path not in valid or line not in valid[path]:
            continue
        sev = str(it.get("severity", "low")).lower()
        out.append({"file": path, "line": line, "severity": sev if sev in ("high", "medium", "low") else "low",
                    "rule": "llm", "message": str(it.get("message", ""))[:500],
                    "suggestion": str(it.get("suggestion", ""))[:500], "source": "llm"})
    return out


def review(files, provider, model, host=None, base_url=None, api_key=None):
    prompt = build_prompt(files)
    if provider == "ollama":
        text = call_ollama(prompt, model, host or os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    else:
        text = call_openai(prompt, model, base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                           api_key or os.environ["OPENAI_API_KEY"])
    return validate(parse_findings(text), files)
