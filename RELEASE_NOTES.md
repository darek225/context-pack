# ContextPack v0.1.0

First release.

## What is in it

- `contextpack.py`: single file Python 3 program, stdlib only, no dependencies.
- Packs a repo into `context.md` (file contents under path headers, fenced code blocks) and `manifest.txt` (included files with token counts and a total, skipped files with reasons).
- Respects `.gitignore`: exact names, simple globs, directory patterns, comments, blank lines, negation, and root anchoring. `.git` is always skipped.
- Skips binary files by extension and by content check, and files over 1,000,000 bytes.
- Token estimate is chars/4. Files are included smallest first until the `--budget` limit (default 100000) is reached.

## Changes in the v0.1.0 polish pass (2026-12-12)

User visible behavior changed in these ways:

- Run summary is now a labeled block: files included, files skipped, tokens against budget, and both output paths.
- `manifest.txt` columns are aligned: file paths are padded and token counts are right aligned, instead of tab separated.
- `--budget` now accepts a k/m suffix, for example `--budget 100k` or `--budget 1m`, in addition to a plain integer.
- An output location that cannot be written now prints a one line error to stderr and exits 2, instead of a traceback. Missing path and not a directory errors are now distinct messages.
- Symlinks that point outside the packed tree are no longer followed. They are skipped and listed in the manifest with the reason. Symlinked directories are skipped the same way.

## Verified

- Smoke test (`smoke_test.py`) passes: gitignore exclusion, binary skip, and a 50 token test budget are all asserted against a fixture tree.
- Real run on `~/workspace/backseat-dev` with `--budget 20000`: 26 files included, 16923 estimated tokens against the 20000 budget, 29 files skipped. The earlier 100000 budget run included 32 files at 72872 tokens with 23 skipped. Sample output is no longer kept in the repo; see the README example and `assets/demo.png`.

## Known limits

- Only the root `.gitignore` is read. Nested `.gitignore` files and the global git excludes file are not.
- Glob support is a simple subset. `**` patterns are treated as plain fnmatch globs.
- Token counts are an estimate (chars/4), not a tokenizer count.
- `.svg` files are treated as text, which they are, so image heavy repos may want to gitignore them.
