import os
from dotenv import load_dotenv
import psycopg

load_dotenv(override=True)
url = os.getenv("DATABASE_URL")

if not url:
    print("ERROR: DATABASE_URL is not set")
    exit(1)

try:
    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database(), current_schema();")
            db, schema = cur.fetchone()
            print(f"Connected! Database: {db} | Schema: {schema}")

            cur.execute("""
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_type = 'BASE TABLE'
                  AND table_schema NOT IN ('pg_catalog', 'information_schema')
                ORDER BY table_schema, table_name;
            """)
            tables = cur.fetchall()
            print(f"Tables ({len(tables)}):")
            for schema_name, table_name in tables:
                print(f"  {schema_name}.{table_name}")
except Exception as e:
    print(f"Connection FAILED: {e}")
    exit(1)
