import os
from pathlib import Path

import requests
import psycopg

from dotenv import load_dotenv
from psycopg.types.json import Jsonb


# -----------------------------
# CONFIGURACION ENTORNO
# -----------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

PROJECT_ROOT = SCRIPT_DIR.parent

ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_PATH)


# -----------------------------
# CONFIGURACION POSTGRESQL
# -----------------------------

DB_HOST = os.environ["DB_HOST"]
DB_PORT = int(os.environ["DB_PORT"])
DB_NAME = os.environ["DB_NAME"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]


# -----------------------------
# CONFIGURACION API
# -----------------------------

url = "https://api.fda.gov/drug/event.json"

params = {
    "search": "receivedate:[20260101 TO 20260201] AND primarysource.qualification:[1 TO 3]",
    "limit": 5
}


# -----------------------------
# CONSULTAR API
# -----------------------------

response = requests.get(
    url,
    params=params,
    timeout=30
)

response.raise_for_status()

data = response.json()

reports = data.get("results", [])


# -----------------------------
# CONECTAR POSTGRESQL
# -----------------------------

with psycopg.connect(
    host=DB_HOST,
    port=DB_PORT,
    dbname=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD
) as conn:

    with conn.cursor() as cursor:

        # -----------------------------
        # INSERTAR REGISTROS
        # -----------------------------

        for report in reports:

            safetyreportid = report.get(
                "safetyreportid"
            )

            receivedate = report.get(
                "receivedate"
            )

            cursor.execute(
                """
                INSERT INTO faers_raw (
                    safetyreportid,
                    receivedate,
                    raw_json
                )
                VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (
                    safetyreportid,
                    receivedate,
                    Jsonb(report)
                )
            )


print(f"Procesados {len(reports)} registros")