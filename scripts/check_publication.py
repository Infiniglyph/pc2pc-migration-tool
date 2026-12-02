"""Check the small, explicit set of files intended for this public repository.

This is a packaging guard, not a complete personal-data or secret detector.
Run it before staging. Review the exact staged content separately.
"""

from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent.parent
PUBLIC_FILES = {
    ".github/workflows/checks.yml",
    ".gitignore",
    "CONTRIBUTING.md",
    "LICENSE",
    "README.md",
    "docs/inventory-and-mapping.md",
    "docs/privacy-and-archives.md",
    "docs/temporary-access-cleanup.md",
    "docs/transfer-and-restore.md",
    "docs/validation-and-troubleshooting.md",
    "examples/mapping.example.json",
    "scripts/check_publication.py",
    "tests/test_migration_manifest.py",
    "tools/migration_manifest.py",
}

# Actual machine-specific identifiers require a separate private review.
SUSPICIOUS = [
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("access token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{24,})\b")),
    ("Windows account SID", re.compile(r"\bS-1-5-21-\d+-\d+-\d+-\d+\b")),
    ("profile path", re.compile(r"(?i)[A-Z]:[\\/]+Users[\\/]+(?!<|\{|%)[A-Za-z0-9_. -]+[\\/]")),
]


def main() -> int:
    failures = []
    discovered = set()
    pending = [ROOT]
    while pending:
        directory = pending.pop()
        for path in directory.iterdir():
            if path.name in {".git", "__pycache__"}:
                continue
            relative = path.relative_to(ROOT).as_posix()
            name_surrogate = bool(getattr(path.lstat(), "st_reparse_tag", 0) & 0x20000000)
            if path.is_symlink() or name_surrogate:
                failures.append(f"Linked path: {relative}")
                continue
            if path.is_dir():
                pending.append(path)
                continue
            discovered.add(relative)
            if relative not in PUBLIC_FILES:
                failures.append(f"Unapproved file: {relative}")
                continue
            if path.stat().st_size > 150_000:
                failures.append(f"Unexpectedly large public file: {relative}")
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                failures.append(f"Public files must be UTF-8 text: {relative}")
                continue
            for label, pattern in SUSPICIOUS:
                if pattern.search(content):
                    failures.append(f"Possible {label}: {relative}")
    for relative in sorted(PUBLIC_FILES - discovered):
        failures.append(f"Missing approved file: {relative}")
    if failures:
        print("PUBLICATION CHECK FAILED")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"PASS: {len(discovered)} approved text files; review the staged diff before publication.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
