-- Run once as the "postgres" superuser (for example from DBeaver).
-- Replace the password before running. Use a long random value.
CREATE ROLE jelaan_app WITH LOGIN PASSWORD 'CHANGE_ME_STRONG_PASSWORD'
    NOSUPERUSER NOCREATEROLE;
-- Needed only on a development machine so Django can create a test database:
-- ALTER ROLE jelaan_app CREATEDB;

CREATE DATABASE jelaan_it_db OWNER jelaan_app ENCODING 'UTF8';
REVOKE ALL ON DATABASE jelaan_it_db FROM PUBLIC;
