#!/usr/bin/env python3
"""Smoke test for contextpack.py. Builds a fixture tree and asserts:
- a gitignored file is excluded and listed as gitignored in the manifest
- a binary file is skipped and listed as binary in the manifest
- the manifest total respects a small test budget, and a file that does
  not fit is listed as over budget
Prints PASS/FAIL and exits 0 on PASS, 1 on FAIL. Stdlib only.
"""

import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "contextpack.py")
BUDGET = 50  # tokens


def fail(msg):
    print(f"FAIL: {msg}")
    sys.exit(1)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "repo")
        os.makedirs(os.path.join(repo, "sub"))
        # .gitignore: comment, blank line, exact name, glob, directory pattern
        with open(os.path.join(repo, ".gitignore"), "w") as fh:
            fh.write("# fixture ignore file\n\nsecret.txt\n*.log\nbuild/\n")
        with open(os.path.join(repo, "keep.py"), "w") as fh:
            fh.write("print('keep')\n")  # 14 chars -> 4 tokens
        with open(os.path.join(repo, "secret.txt"), "w") as fh:
            fh.write("this should never be packed\n")
        with open(os.path.join(repo, "debug.log"), "w") as fh:
            fh.write("log line\n")
        os.makedirs(os.path.join(repo, "build"))
        with open(os.path.join(repo, "build", "out.txt"), "w") as fh:
            fh.write("built artifact\n")
        with open(os.path.join(repo, "image.png"), "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
        with open(os.path.join(repo, "blob.bin"), "wb") as fh:
            fh.write(b"\x00\x01\x02" * 32)  # binary by content, not just extension
        with open(os.path.join(repo, "big.txt"), "w") as fh:
            fh.write("x" * 400 + "\n")  # 401 chars -> 101 tokens, over the 50 budget alone

        out = os.path.join(tmp, "out")
        proc = subprocess.run(
            [sys.executable, TOOL, repo, "--budget", str(BUDGET), "--out", out],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            fail(f"contextpack exited {proc.returncode}: {proc.stdout} {proc.stderr}")

        manifest_path = os.path.join(out, "manifest.txt")
        context_path = os.path.join(out, "context.md")
        if not os.path.isfile(manifest_path) or not os.path.isfile(context_path):
            fail("manifest.txt or context.md missing")
        manifest = open(manifest_path).read()
        context = open(context_path).read()

        # Gitignored files excluded, with reason.
        for name in ("secret.txt", "debug.log", "build/"):
            if name not in manifest:
                fail(f"{name} missing from manifest")
        for line in manifest.splitlines():
            if line.startswith("secret.txt") and "gitignored" not in line:
                fail(f"secret.txt not listed as gitignored: {line}")
            if line.startswith("debug.log") and "gitignored" not in line:
                fail(f"debug.log not listed as gitignored: {line}")
        if "this should never be packed" in context:
            fail("gitignored secret.txt content leaked into context.md")

        # Binary files skipped, with reason.
        for name in ("image.png", "blob.bin"):
            matched = [ln for ln in manifest.splitlines() if ln.startswith(name)]
            if not matched or "binary" not in matched[0]:
                fail(f"{name} not listed as binary in manifest: {matched}")

        # Budget respected and parsed from the manifest itself.
        total = None
        for line in manifest.splitlines():
            if line.startswith("Total included tokens:"):
                total = int(line.rsplit(":", 1)[1].strip())
        if total is None:
            fail("manifest has no total line")
        if total > BUDGET:
            fail(f"manifest total {total} exceeds budget {BUDGET}")
        over = [ln for ln in manifest.splitlines() if ln.startswith("big.txt")]
        if not over or "over budget" not in over[0]:
            fail(f"big.txt not listed as over budget: {over}")

        # The small keeper file actually made it in.
        if "keep.py" not in context or "print('keep')" not in context:
            fail("keep.py missing from context.md")

    print(f"PASS: gitignore exclusion, binary skip, and budget ({BUDGET} tokens) all verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
