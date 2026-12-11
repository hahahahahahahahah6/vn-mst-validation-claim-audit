# Vietnamese tax number claim audit

This tool compares selected documentation statements about MST (Ma so thue) with static Python call evidence. It does not execute the inspected project or establish whether a number belongs to a real taxpayer. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m vn_mst_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to the `validate` or `is_valid` functions in `stdnum.vn.mst` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended number. Review findings manually.

Example statements and finding identifiers:

```text
validate mst number
no mst validation
documented-vn-mst-validation-claim-false
documented-no-vn-mst-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

For python-stdnum 2.2, the number has 10 digits: a two-digit province, a seven-digit sequence from 0000001 through 9999999, and a check digit. Branches add three digits from 001 through 999, usually separated by a dash, for 13 digits total. The library checks length (including an empty string), format, components, then checksum, in that order. The check digit uses weights 31, 29, 23, 19, 17, 13, 7, 5, and 3, and equals 10 minus the sum modulo 11. Compaction strips spaces, hyphens and dots anywhere and strips the ends. Formatting leaves 10 digits unchanged and inserts a dash before the final three digits for 13 digits. The module exposes `validate`, `is_valid`, `compact`, `clean`, `format`, and `calc_check_digit`. This scanner does not reimplement it.

Run tests with `python3 -m unittest discover -s tests -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
