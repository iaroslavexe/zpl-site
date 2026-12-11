#!/usr/bin/env python3
"""Готовит dist-mirror/ для хостинга в Yandex Object Storage.

Отличия от Cloudflare Pages, которые нужно компенсировать:
- Object Storage не умеет «чистые» URL (/stages -> stages.html),
  поэтому X.html превращаем в X/index.html (хостинг сам делает 302 на слэш);
- _headers и _redirects — фишки Cloudflare, их не заливаем;
- служебный archive/entity.html не нужен;
- на мирроре ставим robots.txt с запретом индексации.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "dist"
DST = ROOT / "dist-mirror"

SKIP_FILES = {"_headers", "_redirects"}
SKIP_RELATIVE = {Path("archive/entity.html")}
KEEP_AS_IS = {"index.html", "404.html"}


def copy_tree() -> None:
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(
        SRC,
        DST,
        ignore=lambda directory, names: [
            name
            for name in names
            if Path(directory, name).relative_to(SRC) in SKIP_RELATIVE
            or (Path(directory) == SRC and name in SKIP_FILES)
        ],
    )


def flatten_pages() -> None:
    """X.html -> X/index.html, кроме index.html и 404.html."""
    for page in sorted(DST.glob("*.html")):
        if page.name in KEEP_AS_IS:
            continue
        target = DST / page.stem / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        page.replace(target)


def write_robots() -> None:
    (DST / "robots.txt").write_text(
        "User-agent: *\nDisallow: /\n", encoding="utf-8"
    )


def main() -> None:
    if not SRC.exists():
        raise SystemExit("нет dist/ — сначала запусти python -m app.build")
    copy_tree()
    flatten_pages()
    write_robots()

    pages = sum(1 for _ in DST.rglob("index.html"))
    total = sum(1 for _ in DST.rglob("*") if _.is_file())
    print(f"dist-mirror готов: {pages} страниц, {total} файлов")


if __name__ == "__main__":
    main()
