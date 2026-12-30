-- One row per version of an assessment sent. A sender sending the same text twice keeps the first row.
CREATE TABLE IF NOT EXISTS notes (
  id INTEGER PRIMARY KEY,
  about TEXT NOT NULL,                  -- mynotes.js idOf(): the closure or launch
  sender TEXT NOT NULL,                 -- the address Access signed in
  sent_at TEXT NOT NULL,                -- UTC
  hash TEXT NOT NULL,                   -- SHA-256 of body
  body TEXT NOT NULL,                   -- mynotes.js envelope(), cleaned
  status TEXT NOT NULL DEFAULT 'new',   -- new, checked
  checked_at TEXT,
  verdict TEXT,                         -- supported, contradicted, cannot tell
  why TEXT,
  UNIQUE (sender, hash)
);
CREATE INDEX IF NOT EXISTS notes_sender ON notes (sender, sent_at);
CREATE INDEX IF NOT EXISTS notes_status ON notes (status);
