import pickle
import sqlite3
from datetime import datetime
from pathlib import Path

from rank_bm25 import BM25Okapi

from . import normalize

VERSION = "1.0"


def build_index(db_path: str):
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT id, source, garment_type, size_range, section, step_number, page_number, raw_text, normalized_text FROM chunks"
    ).fetchall()
    conn.close()

    chunks = [
        {
            "id": r[0], "source": r[1], "garment_type": r[2], "size_range": r[3],
            "section": r[4], "step_number": r[5], "page_number": r[6],
            "raw_text": r[7], "normalized_text": r[8],
        }
        for r in rows
    ]

    tokenized = [normalize.tokenize(c["normalized_text"]) for c in chunks]
    bm25 = BM25Okapi(tokenized)
    return bm25, chunks


def save_index(bm25, chunks: list, index_dir: str, db_path: str):
    index_dir = Path(index_dir)
    index_dir.mkdir(parents=True, exist_ok=True)

    with open(index_dir / "bm25.pkl", "wb") as f:
        pickle.dump(bm25, f)
    with open(index_dir / "chunks.pkl", "wb") as f:
        pickle.dump(chunks, f)

    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT OR REPLACE INTO index_meta (id, built_at, chunk_count, version) VALUES (1, ?, ?, ?)",
        (datetime.utcnow().isoformat(), len(chunks), VERSION),
    )
    conn.commit()
    conn.close()


def load_index(index_dir: str):
    index_dir = Path(index_dir)
    with open(index_dir / "bm25.pkl", "rb") as f:
        bm25 = pickle.load(f)
    with open(index_dir / "chunks.pkl", "rb") as f:
        chunks = pickle.load(f)
    return bm25, chunks


def index_exists(index_dir: str) -> bool:
    index_dir = Path(index_dir)
    return (index_dir / "bm25.pkl").exists() and (index_dir / "chunks.pkl").exists()


if __name__ == "__main__":
    base = Path(__file__).parent.parent
    db = base / "db" / "patterns.db"
    idx_dir = base / "db"

    print("Building index...")
    bm25, chunks = build_index(str(db))
    save_index(bm25, chunks, str(idx_dir), str(db))
    print(f"Index built: {len(chunks)} chunks")
