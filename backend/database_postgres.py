import psycopg2
import psycopg2.extras
import os
import sys
from urllib.parse import urlparse
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import DB_PATH, DB_TYPE

def get_connection():
    """Retorna uma conexão com o banco de dados PostgreSQL"""
    if DB_TYPE == 'postgresql':
        # Parse da URL de conexão com suporte a caracteres especiais na senha
        try:
            parsed = urlparse(DB_PATH)
            conn = psycopg2.connect(
                host=parsed.hostname,
                port=parsed.port or 5432,
                database=parsed.path.lstrip('/'),
                user=parsed.username,
                password=parsed.password
            )
            return conn
        except Exception as e:
            # Fallback: tentar conexão direta se o parse falhar
            print(f"Tentando conexão direta (sem parse): {e}")
            return psycopg2.connect(DB_PATH)
    else:
        # Fallback para SQLite se necessário
        import sqlite3
        return sqlite3.connect(DB_PATH)

def init_db():
    """Inicializa o banco de dados PostgreSQL"""
    if DB_TYPE != 'postgresql':
        # Se não for PostgreSQL, usar o SQLite
        from database import init_db as init_sqlite
        init_sqlite()
        return

    conn = get_connection()
    criar_tabelas_postgres(conn)
    conn.close()

def criar_tabelas_postgres(conn):
    """Cria as tabelas no PostgreSQL"""
    cursor = conn.cursor()

    # Executar o script de migração
    migration_path = os.path.join(os.path.dirname(__file__), '..', 'migration_postgres.sql')
    if os.path.exists(migration_path):
        with open(migration_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()
        cursor.execute(sql_script)
        conn.commit()
        print("Tabelas criadas/atualizadas no PostgreSQL")
    else:
        print("Arquivo migration_postgres.sql não encontrado")

def dict_cursor():
    """Retorna um cursor que retorna resultados como dicionários"""
    conn = get_connection()
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)