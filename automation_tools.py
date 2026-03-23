#!/usr/bin/env python3
"""
Automation tools:
1) Rename file otomatis
2) Scraping sederhana
3) Auto data processing (CSV)
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen


def parse_csv_columns(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def rename_files(
    target_dir: Path,
    prefix: str,
    start: int,
    extension: str | None,
    dry_run: bool,
) -> None:
    if not target_dir.exists() or not target_dir.is_dir():
        raise ValueError(f"Folder tidak ditemukan: {target_dir}")

    normalized_ext = None
    if extension:
        normalized_ext = extension.lower()
        if not normalized_ext.startswith("."):
            normalized_ext = f".{normalized_ext}"

    files = [
        item
        for item in sorted(target_dir.iterdir(), key=lambda p: p.name.lower())
        if item.is_file() and (normalized_ext is None or item.suffix.lower() == normalized_ext)
    ]

    if not files:
        print("Tidak ada file yang cocok untuk di-rename.")
        return

    width = max(3, len(str(start + len(files))))
    print(f"Total file: {len(files)}")

    for index, src in enumerate(files, start=start):
        new_name = f"{prefix}_{index:0{width}d}{src.suffix.lower()}"
        dst = src.with_name(new_name)

        if dst.exists() and dst != src:
            print(f"SKIP (target sudah ada): {src.name} -> {dst.name}")
            continue

        print(f"{src.name} -> {dst.name}")
        if not dry_run and dst != src:
            src.rename(dst)

    if dry_run:
        print("Mode dry-run aktif: tidak ada file yang benar-benar diubah.")


@dataclass
class ScrapeData:
    title: str = ""
    headings: list[str] | None = None
    links: list[str] | None = None

    def __post_init__(self) -> None:
        if self.headings is None:
            self.headings = []
        if self.links is None:
            self.links = []


class SimpleHTMLScraper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.data = ScrapeData()
        self._in_title = False
        self._heading_depth = 0
        self._capture_heading = False
        self._current_heading: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "title":
            self._in_title = True
        elif re.fullmatch(r"h[1-3]", tag):
            self._capture_heading = True
            self._heading_depth += 1
        elif tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.data.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        elif re.fullmatch(r"h[1-3]", tag) and self._capture_heading:
            self._heading_depth = max(0, self._heading_depth - 1)
            if self._heading_depth == 0:
                heading = " ".join(part.strip() for part in self._current_heading if part.strip()).strip()
                if heading:
                    self.data.headings.append(heading)
                self._current_heading = []
                self._capture_heading = False

    def handle_data(self, data: str) -> None:
        chunk = data.strip()
        if not chunk:
            return
        if self._in_title:
            self.data.title = f"{self.data.title} {chunk}".strip()
        if self._capture_heading:
            self._current_heading.append(chunk)


def scrape_simple(url: str, output_path: Path | None, limit_links: int) -> None:
    request = Request(
        url=url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; PythonAutomationScript/1.0)"
        },
    )

    try:
        with urlopen(request, timeout=20) as response:
            html = response.read().decode("utf-8", errors="replace")
    except HTTPError as err:
        raise RuntimeError(f"HTTP error {err.code} saat akses {url}") from err
    except URLError as err:
        raise RuntimeError(f"Gagal akses URL: {url}. Detail: {err.reason}") from err

    parser = SimpleHTMLScraper()
    parser.feed(html)

    result = {
        "url": url,
        "title": parser.data.title,
        "headings": parser.data.headings[:20],
        "links": parser.data.links[: max(0, limit_links)],
    }

    pretty = json.dumps(result, indent=2, ensure_ascii=False)
    if output_path:
        output_path.write_text(pretty, encoding="utf-8")
        print(f"Hasil scraping disimpan ke: {output_path}")
    else:
        print(pretty)


def auto_process_csv(
    input_csv: Path,
    output_csv: Path,
    strip_columns: list[str],
    lowercase_columns: list[str],
    dedup_key: str | None,
) -> None:
    if not input_csv.exists():
        raise ValueError(f"File input tidak ditemukan: {input_csv}")

    with input_csv.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []

    if not fieldnames:
        raise ValueError("CSV tidak memiliki header.")

    seen_keys: set[str] = set()
    cleaned_rows: list[dict[str, str]] = []

    for row in rows:
        new_row = {key: (value or "") for key, value in row.items()}

        for col in strip_columns:
            if col in new_row:
                new_row[col] = new_row[col].strip()

        for col in lowercase_columns:
            if col in new_row:
                new_row[col] = new_row[col].lower()

        if dedup_key:
            key_val = new_row.get(dedup_key, "")
            if key_val in seen_keys:
                continue
            seen_keys.add(key_val)

        cleaned_rows.append(new_row)

    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    print(f"Input rows : {len(rows)}")
    print(f"Output rows: {len(cleaned_rows)}")
    print(f"File hasil : {output_csv}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Script Python untuk rename, scraping sederhana, dan auto data processing."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    parser_rename = subparsers.add_parser("rename", help="Rename file otomatis.")
    parser_rename.add_argument("--dir", required=True, type=Path, help="Folder target file.")
    parser_rename.add_argument("--prefix", default="file", help="Prefix nama file baru.")
    parser_rename.add_argument("--start", default=1, type=int, help="Nomor awal.")
    parser_rename.add_argument("--ext", default=None, help="Filter extension, contoh: jpg atau .jpg.")
    parser_rename.add_argument(
        "--dry-run",
        action="store_true",
        help="Tampilkan rencana rename tanpa mengubah file.",
    )

    parser_scrape = subparsers.add_parser("scrape", help="Scraping sederhana dari halaman web.")
    parser_scrape.add_argument("--url", required=True, help="URL halaman yang akan di-scrape.")
    parser_scrape.add_argument("--output", type=Path, default=None, help="File output JSON.")
    parser_scrape.add_argument(
        "--limit-links",
        type=int,
        default=20,
        help="Batas jumlah link yang disimpan.",
    )

    parser_process = subparsers.add_parser(
        "process", help="Auto processing CSV: trim, lowercase, deduplicate."
    )
    parser_process.add_argument("--input", required=True, type=Path, help="File CSV input.")
    parser_process.add_argument("--output", required=True, type=Path, help="File CSV output.")
    parser_process.add_argument(
        "--strip-columns",
        default="",
        help="Kolom dipisah koma untuk trim spasi. Contoh: nama,email",
    )
    parser_process.add_argument(
        "--lowercase-columns",
        default="",
        help="Kolom dipisah koma untuk lowercase. Contoh: email,kota",
    )
    parser_process.add_argument(
        "--dedup-key",
        default=None,
        help="Nama kolom untuk hapus data duplikat berdasarkan nilai kolom tersebut.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "rename":
        rename_files(
            target_dir=args.dir,
            prefix=args.prefix,
            start=args.start,
            extension=args.ext,
            dry_run=args.dry_run,
        )
    elif args.command == "scrape":
        scrape_simple(url=args.url, output_path=args.output, limit_links=args.limit_links)
    elif args.command == "process":
        auto_process_csv(
            input_csv=args.input,
            output_csv=args.output,
            strip_columns=parse_csv_columns(args.strip_columns),
            lowercase_columns=parse_csv_columns(args.lowercase_columns),
            dedup_key=args.dedup_key,
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
