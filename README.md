# Male Sewing Pattern RAG

A fully local, keyword-based RAG (Retrieval-Augmented Generation) pipeline for male sewing patterns. Uses BM25 retrieval — no embeddings, no external APIs, no hallucination. If no relevant chunk exceeds the confidence threshold, it returns "not found" rather than guessing.

## Setup

```bash
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"
```

## Usage

1. Drop your PDF pattern files into `data/patterns/`
2. Run the app:
   ```bash
   streamlit run app.py
   ```
3. Upload PDFs via the sidebar or let the app auto-ingest from `data/patterns/`
4. Search using natural language queries

You can also run ingestion and indexing from the command line:

```bash
python -m src.ingest    # Parse PDFs → chunks → SQLite
python -m src.index     # Build BM25 index from DB
```

## Tuning

**Confidence threshold:** Edit `MIN_SCORE_THRESHOLD` in [src/query.py](src/query.py). The default is `0.01`. Raise it to require stronger matches; lower it to surface more results.

**Synonym expansion:** Add entries to `SYNONYMS` or `ABBREVIATIONS` in [src/thesaurus.py](src/thesaurus.py) to improve recall for domain-specific terms.

## How It Works

- PDFs are parsed with `pdfplumber`, split into section-level chunks, and stored in SQLite
- Each chunk is normalized: abbreviations expanded, synonyms resolved, stemmed
- A BM25Okapi index is built over the normalized corpus and persisted to disk
- Queries are tokenized the same way, stopwords removed, then scored against the index
- Results are returned verbatim from source documents — no text is generated or inferred

## Notes

- This system **never generates text**. All answers come directly from your uploaded pattern documents.
- Filters for garment type and size range are available in the sidebar.
- The index is stored as pickle files in `db/` alongside the SQLite database.
