-- Açık Kur'an SQLite Şeması
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS surahs (
    id INTEGER PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    name_tr TEXT NOT NULL,
    name_ar TEXT,
    meaning TEXT,
    ayah_count INTEGER NOT NULL,
    mushaf_page INTEGER
);

CREATE TABLE IF NOT EXISTS ayahs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    surah_id INTEGER NOT NULL REFERENCES surahs(id) ON DELETE CASCADE,
    ayah_number INTEGER NOT NULL,
    arabic TEXT,
    transcription TEXT,
    page INTEGER,
    juz INTEGER,
    UNIQUE(surah_id, ayah_number)
);

CREATE TABLE IF NOT EXISTS translations (
    ayah_id INTEGER NOT NULL REFERENCES ayahs(id) ON DELETE CASCADE,
    author TEXT NOT NULL,
    text TEXT NOT NULL,
    footnotes TEXT,
    PRIMARY KEY (ayah_id, author)
);

CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ayah_id INTEGER NOT NULL REFERENCES ayahs(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    arabic TEXT,
    translit TEXT,
    meaning TEXT,
    root TEXT
);

CREATE TABLE IF NOT EXISTS notebooks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Notebook entries ayrı JSON'da tutulacak ama index için tablo da kullanılabilir
-- Basitlik için JSON dosyaları kullanılacak, bu tablo opsiyonel

CREATE INDEX IF NOT EXISTS idx_ayahs_surah ON ayahs(surah_id);
CREATE INDEX IF NOT EXISTS idx_words_ayah ON words(ayah_id);
CREATE INDEX IF NOT EXISTS idx_translations_ayah ON translations(ayah_id);
CREATE INDEX IF NOT EXISTS idx_translations_author ON translations(author);
CREATE INDEX IF NOT EXISTS idx_translations_text ON translations(text);

-- FTS5 metin içi arama için (meal + arapça + okunuş)
CREATE VIRTUAL TABLE IF NOT EXISTS ayahs_fts USING fts5(
    surah_id, ayah_number, arabic, transcription, translation,
    content='',
    tokenize='unicode61'
);
