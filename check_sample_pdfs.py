"""Smoke-test the bundled literature PDFs without calling an API."""

from __future__ import annotations

import argparse
from pathlib import Path

import fitz


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_SAMPLE_DIR = PROJECT_ROOT / "samples" / "real_papers"


def check_pdf(path: Path) -> tuple[bool, str]:
    try:
        with fitz.open(path) as document:
            if document.page_count == 0:
                return False, "PDF has no pages"
            text = "\n".join(page.get_text() for page in document)
            if not text.strip():
                return False, "PDF contains no extractable text"
            return True, f"{document.page_count} page(s), {len(text)} text characters"
    except Exception as exc:
        return False, f"could not read PDF ({type(exc).__name__})"


def main() -> int:
    parser = argparse.ArgumentParser(description="Check bundled literature PDF files")
    parser.add_argument("--directory", type=Path, default=DEFAULT_SAMPLE_DIR)
    args = parser.parse_args()

    files = sorted(args.directory.glob("*.pdf"))
    if not files:
        parser.error(f"No PDF samples found in {args.directory}")

    failures = 0
    for path in files:
        valid, detail = check_pdf(path)
        print(f"{'OK' if valid else 'FAIL'} {path.name} — {detail}")
        failures += not valid

    print(f"\nChecked {len(files)} PDF(s), failures: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
