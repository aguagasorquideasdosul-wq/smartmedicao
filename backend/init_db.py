import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.config import DB_TYPE
from backend.database import init_db as init_sqlite_db
from backend.database_postgres import init_db as init_postgres_db


def main():
    if DB_TYPE == 'sqlite':
        print('Iniciando SQLite local...')
        init_sqlite_db()
        print('SQLite local inicializado com sucesso.')
    else:
        print('Iniciando Postgres/Supabase...')
        init_postgres_db()
        print('Postgres/Supabase inicializado com sucesso.')


if __name__ == '__main__':
    main()
