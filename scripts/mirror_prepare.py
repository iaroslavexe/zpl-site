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
DST_YANDEX = ROOT / "dist-yandex"

SKIP_FILES = {"_headers", "_redirects"}
SKIP_RELATIVE = {Path("archive/entity.html")}
KEEP_AS_IS = {"index.html", "404.html"}


def copy_tree(dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        SRC,
        dst,
        ignore=lambda directory, names: [
            name
            for name in names
            if Path(directory, name).relative_to(SRC) in SKIP_RELATIVE
            or (Path(directory) == SRC and name in SKIP_FILES)
        ],
    )


def flatten_pages(dst: Path) -> None:
    """X.html -> X/index.html, кроме index.html и 404.html."""
    for page in sorted(dst.glob("*.html")):
        if page.name in KEEP_AS_IS:
            continue
        target = dst / page.stem / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        page.replace(target)


def write_robots(dst: Path, disallow: bool) -> None:
    if disallow:
        (dst / "robots.txt").write_text(
            "User-agent: *\nDisallow: /\n", encoding="utf-8"
        )


def main() -> None:
    if not SRC.exists():
        raise SystemExit("нет dist/ — сначала запусти python -m app.build")

    # основной домен: обычный robots.txt с карты сайта (из dist/)
    copy_tree(DST_YANDEX)
    flatten_pages(DST_YANDEX)

    # зеркало: не индексируем, чтобы не плодить дубли
    copy_tree(DST)
    flatten_pages(DST)
    write_robots(DST, disallow=True)

    for name, dst in (("dist-yandex", DST_YANDEX), ("dist-mirror", DST)):
        pages = sum(1 for _ in dst.rglob("index.html"))
        total = sum(1 for _ in dst.rglob("*") if _.is_file())
        print(f"{name} готов: {pages} страниц, {total} файлов")


if __name__ == "__main__":
    main()
