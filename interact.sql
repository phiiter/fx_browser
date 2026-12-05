
-- Copyright (c) 2026 Petteri Silvanto
-- To interact with the database:
-- 1. Open a terminal
-- 2. Run the command: sqlite3 <path_to_your_database_file>, i.e. sqlite3 data/fx_rates.sqlite3
-- 3. Edit this file and run ".read interact.sql" in the sqlite3 terminal to execute the queries


-- Fact_daily_fx_rate (
--     rate_date TEXT NOT NULL CHECK (
--         length(rate_date) = 10 AND date(rate_date) IS NOT NULL
--     ),
--     base_currency TEXT NOT NULL CHECK (base_currency = 'EUR'),
--     quote_currency TEXT NOT NULL CHECK (
--         quote_currency IN ('NOK', 'SEK', 'PLN', 'RON', 'DKK', 'CZK')
--     ),
--     rate REAL NOT NULL CHECK (rate > 0),
--     source TEXT NOT NULL CHECK (source = 'ECB'),
--     retrieved_at TEXT NOT NULL,
--     PRIMARY KEY (rate_date, base_currency, quote_currency)

-- Columns:
-- rate_date | base_currency | quote_currency | rate | source | retrieved_at

SELECT * FROM fact_daily_fx_rate 
WHERE quote_currency = 'SEK'
order by rate_date desc
LIMIT 10;

SELECT '- - - - - - -';

SELECT MAX(rate), rate_date FROM fact_daily_fx_rate 
WHERE quote_currency = 'NOK'
LIMIT 10;

SELECT '- - - - - - -';

SELECT MIN(rate), rate_date FROM fact_daily_fx_rate 
WHERE quote_currency = 'NOK'
LIMIT 10;

SELECT '- - - - - - -';

SELECT rate, rate_date FROM fact_daily_fx_rate 
WHERE quote_currency = 'NOK'
ORDER BY rate
LIMIT 10;