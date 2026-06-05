import shutil
import sqlite3
from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).parent
PATTERNS_DIR = BASE_DIR / "data" / "patterns"
DB_PATH = BASE_DIR / "db" / "patterns.db"
INDEX_DIR = BASE_DIR / "db"
SCHEMA_PATH = BASE_DIR / "schema.sql"

PATTERNS_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def _init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text())
    conn.commit()
    conn.close()


def _get_index_meta():
    try:
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("SELECT built_at, chunk_count FROM index_meta WHERE id=1").fetchone()
        conn.close()
        return row
    except Exception:
        return None


def _chunk_count():
    try:
        conn = sqlite3.connect(DB_PATH)
        count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        conn.close()
        return count
    except Exception:
        return 0


def _run_ingest():
    from src.ingest import ingest_directory
    ingest_directory(str(PATTERNS_DIR), str(DB_PATH))


def _run_index():
    from src.index import build_index, save_index
    bm25, chunks = build_index(str(DB_PATH))
    save_index(bm25, chunks, str(INDEX_DIR), str(DB_PATH))
    return bm25, chunks


def _load_index():
    from src.index import load_index
    return load_index(str(INDEX_DIR))


def _index_exists():
    from src.index import index_exists
    return index_exists(str(INDEX_DIR))


# --- Startup init ---
_init_db()

if "bm25" not in st.session_state:
    st.session_state.bm25 = None
    st.session_state.chunks = None

if _index_exists() and st.session_state.bm25 is None:
    try:
        st.session_state.bm25, st.session_state.chunks = _load_index()
    except Exception:
        pass

# --- Sidebar ---
with st.sidebar:
    st.header("🧵 Pattern RAG")
    st.markdown("---")

    uploaded = st.file_uploader("Upload PDF pattern", type=["pdf"], accept_multiple_files=True)
    if uploaded:
        for f in uploaded:
            dest = PATTERNS_DIR / f.name
            if not dest.exists():
                with open(dest, "wb") as out:
                    shutil.copyfileobj(f, out)
                st.success(f"Saved {f.name}")
        with st.spinner("Ingesting and indexing..."):
            _run_ingest()
            st.session_state.bm25, st.session_state.chunks = _run_index()
        st.success("Re-indexed successfully.")

    st.markdown("---")
    st.subheader("Filters")
    garment_options = ["", "trouser", "shirt", "jacket", "coat", "shorts", "waistcoat"]
    garment_labels = ["All", "Trouser", "Shirt", "Jacket", "Coat", "Shorts", "Waistcoat"]
    garment_sel = st.selectbox("Garment type", options=garment_labels)
    garment_filter = garment_options[garment_labels.index(garment_sel)]

    size_filter = st.text_input("Size range (e.g. 38-46)", value="").strip()

    st.markdown("---")
    if st.button("Re-index patterns"):
        with st.spinner("Building index..."):
            _run_ingest()
            st.session_state.bm25, st.session_state.chunks = _run_index()
        st.success("Index rebuilt.")

    meta = _get_index_meta()
    if meta:
        st.caption(f"Chunks: {meta[1]} | Built: {meta[0][:19]}")
    else:
        st.caption(f"Chunks in DB: {_chunk_count()} | Index: not built")

# --- Main area ---
st.title("🧵 Male Sewing Pattern Search")
st.markdown(
    "Search your sewing pattern library using keyword retrieval. "
    "All results come directly from your uploaded documents — nothing is generated or guessed."
)

pdf_files = list(PATTERNS_DIR.glob("*.pdf"))
if not pdf_files:
    st.info("No patterns found in `data/patterns/`. Upload PDFs using the sidebar to get started.")

query = st.text_input("Search query", placeholder="e.g. how to sew trouser fly, seam allowance for jacket")
search_btn = st.button("Search", type="primary")

if search_btn and query.strip():
    if st.session_state.bm25 is None:
        st.warning("No index loaded. Upload patterns or click 'Re-index patterns' in the sidebar.")
    else:
        from src.query import retrieve
        from src.response import build_response

        filters = {}
        if garment_filter:
            filters["garment_type"] = garment_filter
        if size_filter:
            filters["size_range"] = size_filter

        results = retrieve(
            query,
            st.session_state.bm25,
            st.session_state.chunks,
            top_k=5,
            filters=filters if filters else None,
        )
        response = build_response(results, query)

        if not response["found"]:
            st.warning(response["message"])
        else:
            st.success(response["message"])
            if response["matched_terms"]:
                st.caption(f"Matched terms: `{'`, `'.join(response['matched_terms'])}`")
            for r in response["results"]:
                label = f"[Rank {r['rank']} – Score: {r['score']:.2f}] {r['source']} – {r['section']}"
                with st.expander(label):
                    st.markdown(f"**Citation:** {r['citation']}")
                    st.markdown(f"**Garment:** {r['garment_type']} | **Page:** {r['page']}")
                    st.markdown("---")
                    st.text(r["text"])
