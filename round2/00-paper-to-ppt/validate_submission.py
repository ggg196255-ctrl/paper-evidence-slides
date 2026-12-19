"""Validate Bohrium text-only Skill packaging limits and obvious secret leaks."""
import re
import sys
from pathlib import Path


ALLOWED = {".md", ".py", ".json", ".txt", ""}
REQUIRED = {"SKILL.md", "SUBMISSION.md", "GITHUB_URL.txt"}
SECRET = re.compile(r"(?:PLAYGROUND_TOKEN|GITHUB_TOKEN|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\s*[=:]\s*[^<\s]+", re.I)


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    files = [path for path in root.rglob("*") if path.is_file()]
    errors = []
    if len(files) > 50:
        errors.append(f"file count {len(files)} exceeds 50")
    total = 0
    for path in files:
        relative = path.relative_to(root)
        if path.is_symlink():
            errors.append(f"symlink is forbidden: {relative}")
        if path.suffix.lower() not in ALLOWED:
            errors.append(f"non-text extension: {relative}")
        size = path.stat().st_size
        total += size
        if size > 500 * 1024:
            errors.append(f"file exceeds 500 KB: {relative}")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"not UTF-8 text: {relative}")
            continue
        if SECRET.search(text):
            errors.append(f"possible credential: {relative}")
    if total > 2 * 1024 * 1024:
        errors.append(f"total size {total} exceeds 2 MB")
    missing = REQUIRED - {path.name for path in files if path.parent == root}
    if missing:
        errors.append(f"missing required files: {sorted(missing)}")
    skill = (root / "SKILL.md").read_text(encoding="utf-8") if (root / "SKILL.md").is_file() else ""
    if not re.match(r"^---\s*\n.*?^name:\s*[a-z0-9-]+\s*$.*?^description:\s*\S.*?^---\s*$", skill, re.M | re.S):
        errors.append("SKILL.md frontmatter is missing valid name/description")
    url_lines = (root / "GITHUB_URL.txt").read_text(encoding="utf-8").splitlines() if (root / "GITHUB_URL.txt").is_file() else []
    if not url_lines or not re.match(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/(?:tree|blob)/[A-Za-z0-9_.%+~@/-]+)?/?$", url_lines[0].strip()):
        errors.append("GITHUB_URL.txt first line is not a public GitHub repository URL")
    if len(url_lines) > 1 and url_lines[1].strip() and not (root / url_lines[1].strip()).is_file():
        errors.append("GITHUB_URL.txt second-line relative file does not exist")
    if errors:
        raise SystemExit("FAIL\n- " + "\n- ".join(errors))
    print(f"PASS {len(files)} UTF-8 text files, {total} bytes, required files and frontmatter present")


if __name__ == "__main__":
    main()
