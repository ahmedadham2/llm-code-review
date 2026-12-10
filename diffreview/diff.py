"""Parse a unified diff into added lines with their new-file line numbers."""
import re
from dataclasses import dataclass, field

HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


@dataclass
class FileChange:
    path: str
    added: dict = field(default_factory=dict)  # new line number -> text

    def numbered(self):
        return "\n".join(f"{n}: {t}" for n, t in sorted(self.added.items()))


def parse(diff_text):
    files, cur, new_ln = [], None, 0
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            p = line[4:].strip()
            if p == "/dev/null":
                cur = None
                continue
            cur = FileChange(p[2:] if p.startswith("b/") else p)
            files.append(cur)
        elif line.startswith("--- ") or line.startswith("diff ") or line.startswith("index "):
            continue
        elif line.startswith("@@"):
            m = HUNK.match(line)
            new_ln = int(m.group(1)) if m else 0
        elif cur is not None:
            if line.startswith("+"):
                cur.added[new_ln] = line[1:]
                new_ln += 1
            elif line.startswith("-"):
                pass
            elif line.startswith("\\"):
                pass
            else:
                new_ln += 1
    return [f for f in files if f.added]
