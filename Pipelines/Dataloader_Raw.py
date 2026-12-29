import os
import logging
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
# CONFIGURACION LOGS
# -----------------------------

LOG_DIR = PROJECT_ROOT / "LOG"
LOG_FILE = LOG_DIR / "openfda_requests.log"

LOG_DIR.mkdir(parents=True, exist_ok=True)

request_logger = logging.getLogger("openfda_requests")
request_logger.setLevel(logging.ERROR)
request_logger.propagate = False

if not request_logger.handlers:
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s"
        )
    )
    request_logger.addHandler(file_handler)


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

RANGE_SIZE = 500
MAX_SAFETYREPORTID = 37074688
QUALIFICATION_SEARCH = "primarysource.qualification:[1 TO 3]"
API_KEY = os.environ["FDA_API_KEY"]



# -----------------------------
# EXTRACCION DATOS API OPENFDA
# -----------------------------

total_reports = 0
range_start = 10003300
range_end = range_start + RANGE_SIZE

while range_start <= MAX_SAFETYREPORTID:
    range_end = min(range_end, MAX_SAFETYREPORTID)
    params = {
        "api_key": API_KEY,
        "search": (
            f"safetyreportid:[{range_start} TO {range_end}] "
            f"AND {QUALIFICATION_SEARCH}"
        ),
        "limit": 1000
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )
        response.raise_for_status()
    except requests.exceptions.RequestException as error:
        status_code = (
            error.response.status_code
            if error.response is not None
            else "N/A"
        )
        request_logger.error(
            "Solicitud fallida para safetyreportid=[%s TO %s] "
            "(tipo=%s, status=%s)",
            range_start,
            range_end,
            type(error).__name__,
            status_code
        )
        range_start = range_end
        range_end += RANGE_SIZE
        continue

    reports = response.json().get("results", [])
    total_reports += len(reports)
    print(
        "Total de Reportes extraídos para "
        f"safetyreportid=[{range_start} TO {range_end}]: ",
        len(reports)
    )
            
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

    range_start = range_end
    range_end += RANGE_SIZE


print(f"Cargados {total_reports} registros")