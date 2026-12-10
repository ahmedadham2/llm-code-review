# diffreview: bug review for git diffs, local LLM first

Reads the lines you added in a git diff and reports likely bugs with file, line, severity and a suggested fix. Two layers:

1. **Built-in rules**: instant, no model, no network. Catches a fixed list of known Python bug patterns.
2. **LLM pass**: asks a model for real defects in the added lines. Default is **Ollama on your own machine**, so no API key and no cost. Any OpenAI-compatible API also works.

Only the Python standard library is needed. Python 3.9 or newer.

![demo](demo/screenshot.png)

Video of the run: `demo/demo.mp4`.

## Quick start (no model, no key)

```bash
git clone <this repo> && cd diffreview
pip install .                        # installs the diffreview command, no dependencies
cd /path/to/the/repo/you/want/reviewed
diffreview --base main --provider rules
```

Try the included sample: `./demo/make_demo.sh` builds a throwaway repo with a buggy commit and reviews it.

## With a local model (default, free)

```bash
ollama pull qwen2.5-coder:7b        # any chat model you have works, --model to change
diffreview --base main              # provider defaults to ollama at http://localhost:11434
```

If Ollama is not running, the tool says so and still prints the rule findings. Set `OLLAMA_HOST` for a remote Ollama.

## With an API

```bash
export OPENAI_API_KEY=...           # optional: OPENAI_BASE_URL for other compatible providers
diffreview --provider openai --model gpt-4o-mini
```

## Other options

| Option | Meaning |
|---|---|
| `--diff-file FILE` or `-` | Review a saved diff or stdin instead of calling git |
| `--format text/markdown/json` | Output format. JSON is for scripts |
| `--fail-on high/medium/low/never` | Exit code 1 when a finding at that level exists. Default high. Use it to block merges |
| `--no-rules` | LLM only |

## GitHub Action

`action.yml` runs the review on pull requests and writes the result to the job summary. See `.github/workflows/example-review.yml`. It defaults to rules mode because a GitHub runner has no local model.

## What the rules check (Python)

Mutable default arguments, bare `except:`, `== None`, SQL built with f-strings or `%`/`+`/`.format`, hardcoded secrets, `eval`/`exec`, `subprocess` with `shell=True`, `verify=False`. Comment lines are skipped.

## How the LLM output is kept honest

Models invent line numbers. Every LLM finding is checked against the diff: if it names a file or line that was not added in this diff, it is dropped. Rule findings and LLM findings on the same line are merged, keeping the rule one.

## What is and is not proven

Tested and working (8 automated tests, `pytest -q`):
- Diff parsing with correct line numbers, all rules, comment skipping.
- The Ollama code path, tested against a fake local server that speaks Ollama's chat API. This checks request shape, JSON parsing, location validation, merging and the fallback when Ollama is down.

**Not tested:**
- **I have not run it against a real language model.** The sandbox it was built in had no model. Treat the LLM pass as implemented and unit-tested, not as measured. Review quality will depend on the model, and small local models miss things and over-report.
- The OpenAI-compatible path is tested only through the same JSON handling, not against a live API.
- The GitHub Action file has not been run on GitHub.

The demo in `demo/`: I wrote a sample commit with 5 problems. The rules caught 4. The fifth (a percentage passed where a fraction is expected) is a logic bug rules cannot see; it is what the LLM pass is for. Because I wrote both the rules and the sample, this shows how the tool works. It is not a benchmark.

Python only for the rules. Large diffs are cut to a 12,000 character budget per run (skipped files are noted to the model, not silently reviewed).

## Layout

```
diffreview/  diff.py rules.py llm.py report.py cli.py
tests/       test_review.py
demo/        make_demo.sh, sample_repo_files/, demo.mp4, screenshot.png, output.txt
action.yml   .github/workflows/example-review.yml
```

## Author

Ahmed Adham, computer vision and AI engineer (Giza, Egypt). Open to freelance work on LLM agents and automation.
