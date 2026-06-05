CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT,
    garment_type TEXT,
    size_range TEXT,
    section TEXT,
    step_number INTEGER,
    page_number INTEGER,
    raw_text TEXT,
    normalized_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS index_meta (
    id INTEGER PRIMARY KEY,
    built_at TIMESTAMP,
    chunk_count INTEGER,
    version TEXT
);
