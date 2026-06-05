import re
import sqlite3
import warnings
from pathlib import Path

import pdfplumber

from . import normalize
from .thesaurus import GARMENT_KEYWORDS

SECTION_KEYWORDS = {"materials", "cutting", "sewing", "instructions", "fitting", "notes", "requirements"}

_SIZE_RE = re.compile(r"\b(\d{2})\s*[-–]\s*(\d{2})\b")
_STEP_RE = re.compile(r"^(?:step|stitch step|instruction)\s*(\d+)", re.IGNORECASE)


def _detect_section(line: str) -> str | None:
    stripped = line.strip()
    if not stripped:
        return None
    if stripped.isupper() and len(stripped) < 60:
        lower = stripped.lower()
        for kw in SECTION_KEYWORDS:
            if kw in lower:
                return lower
        return stripped.lower()
    lower = stripped.lower()
    for kw in SECTION_KEYWORDS:
        if lower == kw or lower.startswith(kw + " "):
            return kw
    return None


def _detect_garment(text: str) -> str:
    lower = text.lower()
    for garment, keywords in GARMENT_KEYWORDS.items():
        for kw in keywords:
            if kw in lower:
                return garment
    return "unknown"


def _detect_size_range(text: str) -> str | None:
    match = _SIZE_RE.search(text)
    if match:
        return f"{match.group(1)}-{match.group(2)}"
    return None


def _detect_step(text: str) -> int | None:
    for line in text.splitlines():
        match = _STEP_RE.match(line.strip())
        if match:
            return int(match.group(1))
    return None


def extract_chunks_from_pdf(pdf_path: str) -> list:
    pdf_path = Path(pdf_path)
    source = pdf_path.stem
    chunks = []

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                try:
                    page_text = page.extract_text() or ""
                    try:
                        tables = page.extract_tables()
                        for table in (tables or []):
                            for row in table:
                                row_text = "\t".join(cell or "" for cell in row)
                                page_text += "\n" + row_text
                    except Exception:
                        pass

                    lines = page_text.splitlines()
                    current_section = "general"
                    current_lines = []

                    for line in lines:
                        detected = _detect_section(line)
                        if detected:
                            if current_lines:
                                chunk_text = "\n".join(current_lines).strip()
                                if chunk_text:
                                    chunks.append(_make_chunk(
                                        source, chunk_text, current_section, page_num
                                    ))
                            current_section = detected
                            current_lines = []
                        else:
                            current_lines.append(line)

                    if current_lines:
                        chunk_text = "\n".join(current_lines).strip()
                        if chunk_text:
                            chunks.append(_make_chunk(
                                source, chunk_text, current_section, page_num
                            ))

                except Exception as e:
                    warnings.warn(f"Failed to parse page {page_num} of {pdf_path}: {e}")

    except Exception as e:
        warnings.warn(f"Failed to open {pdf_path}: {e}")

    return chunks


def _make_chunk(source: str, text: str, section: str, page_num: int) -> dict:
    return {
        "source": source,
        "garment_type": _detect_garment(text),
        "size_range": _detect_size_range(text),
        "section": section,
        "step_number": _detect_step(text),
        "page_number": page_num,
        "raw_text": text,
    }


def _init_db(db_path: Path):
    schema = Path(__file__).parent.parent / "schema.sql"
    conn = sqlite3.connect(db_path)
    conn.executescript(schema.read_text())
    conn.commit()
    conn.close()


def ingest_directory(patterns_dir: str, db_path: str):
    patterns_dir = Path(patterns_dir)
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _init_db(db_path)

    conn = sqlite3.connect(db_path)
    existing = {row[0] for row in conn.execute("SELECT DISTINCT source FROM chunks").fetchall()}

    pdf_files = list(patterns_dir.rglob("*.pdf"))
    files_processed = 0
    total_chunks = 0

    for pdf_path in pdf_files:
        source = pdf_path.stem
        if source in existing:
            print(f"Skipping already-ingested: {source}")
            continue

        print(f"Ingesting: {pdf_path.name}")
        raw_chunks = extract_chunks_from_pdf(str(pdf_path))

        for chunk in raw_chunks:
            chunk["normalized_text"] = normalize.normalize_text(chunk["raw_text"])
            conn.execute(
                """INSERT INTO chunks
                   (source, garment_type, size_range, section, step_number,
                    page_number, raw_text, normalized_text)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    chunk["source"], chunk["garment_type"], chunk["size_range"],
                    chunk["section"], chunk["step_number"], chunk["page_number"],
                    chunk["raw_text"], chunk["normalized_text"],
                ),
            )

        conn.commit()
        files_processed += 1
        total_chunks += len(raw_chunks)
        print(f"  -> {len(raw_chunks)} chunks")

    conn.close()
    print(f"\nDone. Files processed: {files_processed}, Total chunks: {total_chunks}")


if __name__ == "__main__":
    import sys
    base = Path(__file__).parent.parent
    patterns = base / "data" / "patterns"
    db = base / "db" / "patterns.db"
    ingest_directory(str(patterns), str(db))
