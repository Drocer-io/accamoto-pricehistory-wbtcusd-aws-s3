"""Check simple inline Markdown links and page structure with Python 3."""
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
pages = [root / name for name in sys.argv[2:]] or sorted(root.rglob("*.md"))
errors = []
for page in pages:
    if not page.is_file() or root not in page.resolve().parents:
        errors.append(f"Invalid page {page}")
        continue
    fence = ""
    titles = 0
    for n, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
        where = f"{page.relative_to(root)}:{n}"
        if fence:
            if re.fullmatch(re.escape(fence[0]) + "{%d,}" % len(fence), line.strip()):
                fence = ""
            continue
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker:
            fence = marker[1]
            continue
        titles += line.startswith("# ")
        line = re.sub(r"`[^`]*`", "", line)
        for img, label, url in re.findall(r'(!?)\[([^\]]*)\]\(([^\s)]*)\)', line):
            if img and not label.strip():
                errors.append(f"{where} missing image description")
            link = urlsplit(url)
            if link.scheme or link.netloc or not link.path:
                continue
            target = (page.parent / unquote(link.path)).resolve()
            if (target != root and root not in target.parents) or not target.exists():
                errors.append(f"{where} unresolved local path {url}")
    if fence or titles != 1:
        errors.append(f"{page} H1 count {titles}, open fence {fence!r}")
print(f"{len(pages)} pages, {len(errors)} findings")
for error in errors:
    print(error)
sys.exit(int(bool(errors) or not pages))
