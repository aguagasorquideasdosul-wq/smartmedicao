# config.py
import os

# Caminhos relativos com base no diretório atual do arquivo config.py
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

DB_PATH = os.path.join(BASE_DIR, "db", "medidores.db")
DB_TEST_PATH = os.path.join(BASE_DIR, "db", "test.db")

# Se estiver rodando com TEST_MODE, usa test.db
if os.environ.get("TEST_MODE") == "1":
    DB_PATH = DB_TEST_PATH
