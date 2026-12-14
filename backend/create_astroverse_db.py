
from getpass import getpass
import psycopg

print("AstroVerse Database Setup")

db_url = getpass("Paste your NEW External Database URL: ").strip()

try:
    conn = psycopg.connect(
        db_url,
        autocommit=True,
        connect_timeout=20,
        sslmode="require"
    )

    with conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            ("astroverse_db",)
        )

        if cur.fetchone():
            print("astroverse_db already exists!")
        else:
            cur.execute("CREATE DATABASE astroverse_db")
            print("SUCCESS: astroverse_db created!")

    conn.close()

except Exception as e:
    print("Database setup failed:", e)
