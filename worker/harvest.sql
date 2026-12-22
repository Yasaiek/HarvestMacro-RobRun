CREATE TABLE IF NOT EXISTS harvest (
  id      TEXT PRIMARY KEY,  -- losowy numer, nowy przy każdym uruchomieniu programu
  v       TEXT,
  run     INTEGER NOT NULL,  -- 1 = makro teraz zbiera
  tables  INTEGER NOT NULL,
  cpu     REAL, ram REAL, ram_pct REAL,
  at      INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS totals (k TEXT PRIMARY KEY, n INTEGER NOT NULL);
