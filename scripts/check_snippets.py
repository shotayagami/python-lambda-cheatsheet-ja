"""Markdown 内の ```python ブロックをすべて実行し、失敗したブロックを報告する。

使い方: uv run python scripts/check_snippets.py README.md docs/*.md

- ブロックは 1 つずつ、新しい一時ディレクトリで別プロセスとして実行する。
- `def test_` を含むブロックは pytest で実行する。
- AWS には接続しない前提で、ダミーのリージョンと資格情報を環境変数に入れる。
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE = re.compile(r"^(`{3,})python[ \t]*\n(.*?)^\1[ \t]*$", re.M | re.S)
ENV = {
    "AWS_DEFAULT_REGION": "ap-northeast-1",
    "AWS_ACCESS_KEY_ID": "testing",
    "AWS_SECRET_ACCESS_KEY": "testing",
    "AWS_EC2_METADATA_DISABLED": "true",
    "POWERTOOLS_SERVICE_NAME": "cheatsheet",
}


def snippets(path: Path):
    text = path.read_text(encoding="utf-8")
    for m in FENCE.finditer(text):
        yield text.count("\n", 0, m.start()) + 1, m.group(2)


def run(code: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        is_test = "def test_" in code
        file = Path(tmp, "test_snippet.py" if is_test else "snippet.py")
        file.write_text(code, encoding="utf-8")
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", file.name] if is_test else [sys.executable, "-I", file.name]
        return subprocess.run(cmd, cwd=tmp, env={**os.environ, **ENV}, capture_output=True, text=True, timeout=60)


def main(paths: list[str]) -> int:
    total = failed = 0
    for p in map(Path, paths):
        for line, code in snippets(p):
            total += 1
            r = run(code)
            if r.returncode != 0:
                failed += 1
                tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:])
                print(f"FAIL {p}:{line}\n{tail}\n")
    print(f"{total - failed}/{total} snippets passed")
    return 1 if failed or total == 0 else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
