#!/usr/bin/env python3
"""
Script para migrar dados do SQLite para PostgreSQL
"""
import sqlite3
import psycopg2
import os
import sys

# Adicionar backend ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from config import DB_PATH, DB_TYPE

def migrate_data():
    """Migra dados do SQLite para PostgreSQL"""

    if DB_TYPE != 'postgresql':
        print("❌ DATABASE_URL não configurada. Configure primeiro as variáveis de ambiente.")
        return False

    # Caminho do SQLite local. Se não estiver definido, usa db/medidores.db
    base_dir = os.path.abspath(os.path.dirname(__file__))
    sqlite_db_path = os.environ.get('SQLITE_DB_PATH', os.path.join(base_dir, 'db', 'medidores.db'))

    if not os.path.exists(sqlite_db_path):
        print(f"❌ Arquivo SQLite não encontrado: {sqlite_db_path}")
        return False

    # Conectar aos bancos
    sqlite_conn = sqlite3.connect(sqlite_db_path)
    pg_conn = psycopg2.connect(DB_PATH)
    sqlite_cursor = sqlite_conn.cursor()
    pg_cursor = pg_conn.cursor()

    try:
        # Lista de tabelas na ordem correta (respeitando chaves estrangeiras)
        tables = [
            'predios',
            'usuarios',
            'apartamentos',
            'usuario_predio',
            'usuario_apartamento',
            'medidores',
            'leituras',
            'consumos',
            'consumo_tarifas',
            'tarifas',
            'contas_prediais',
            'metodos_prediais',
            'paths'
        ]

        for table in tables:
            print(f"📋 Migrando tabela: {table}")

            # Buscar dados do SQLite
            sqlite_cursor.execute(f"SELECT * FROM {table}")
            rows = sqlite_cursor.fetchall()

            if not rows:
                print(f"   ℹ️ Tabela {table} vazia, pulando...")
                continue

            # Obter nomes das colunas
            sqlite_cursor.execute(f"PRAGMA table_info({table})")
            columns = [col[1] for col in sqlite_cursor.fetchall()]

            # Inserir no PostgreSQL
            placeholders = ','.join(['%s'] * len(columns))
            columns_str = ','.join(columns)
            insert_sql = f"INSERT INTO {table} ({columns_str}) VALUES ({placeholders})"

            pg_cursor.executemany(insert_sql, rows)
            pg_conn.commit()

            print(f"   ✅ {len(rows)} registros migrados")

        print("🎉 Migração concluída com sucesso!")
        return True

    except Exception as e:
        print(f"❌ Erro durante migração: {e}")
        pg_conn.rollback()
        return False

    finally:
        sqlite_conn.close()
        pg_conn.close()

def export_to_sqlite():
    """Exporta dados do PostgreSQL para um novo arquivo SQLite"""

    if DB_TYPE != 'postgresql':
        print("❌ DATABASE_URL não configurada.")
        return False

    # Arquivo SQLite de destino
    sqlite_file = os.path.join(os.path.dirname(DB_PATH.replace('postgresql://', '').split('/')[-1] if 'postgresql' in DB_PATH else DB_PATH), 'backup_from_postgres.db')

    # Conectar aos bancos
    pg_conn = psycopg2.connect(DB_PATH)
    sqlite_conn = sqlite3.connect(sqlite_file)
    pg_cursor = pg_conn.cursor()
    sqlite_cursor = sqlite_conn.cursor()

    try:
        # Criar tabelas no SQLite (usar o script original)
        with open(os.path.join(os.path.dirname(__file__), 'backend', 'database.py'), 'r') as f:
            content = f.read()
            # Extrair apenas o script SQL
            start = content.find("cursor.executescript('''")
            end = content.find("''')", start + 1)
            if start != -1 and end != -1:
                sql_script = content[start+23:end]
                sqlite_cursor.executescript(sql_script)

        # Lista de tabelas
        tables = [
            'predios', 'usuarios', 'apartamentos', 'usuario_predio', 'usuario_apartamento',
            'medidores', 'leituras', 'consumos', 'consumo_tarifas', 'tarifas',
            'contas_prediais', 'metodos_prediais', 'paths'
        ]

        for table in tables:
            print(f"📋 Exportando tabela: {table}")

            # Buscar dados do PostgreSQL
            pg_cursor.execute(f"SELECT * FROM {table}")
            rows = pg_cursor.fetchall()

            if not rows:
                print(f"   ℹ️ Tabela {table} vazia, pulando...")
                continue

            # Obter nomes das colunas do PostgreSQL
            pg_cursor.execute(f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = '{table}'
                ORDER BY ordinal_position
            """)
            columns = [col[0] for col in pg_cursor.fetchall()]

            # Inserir no SQLite
            placeholders = ','.join(['?'] * len(columns))
            columns_str = ','.join(columns)
            insert_sql = f"INSERT INTO {table} ({columns_str}) VALUES ({placeholders})"

            sqlite_cursor.executemany(insert_sql, rows)
            sqlite_conn.commit()

            print(f"   ✅ {len(rows)} registros exportados")

        print(f"🎉 Export concluído! Arquivo: {sqlite_file}")
        return True

    except Exception as e:
        print(f"❌ Erro durante export: {e}")
        return False

    finally:
        pg_conn.close()
        sqlite_conn.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso:")
        print("  python migrate_data.py migrate    # SQLite → PostgreSQL")
        print("  python migrate_data.py export     # PostgreSQL → SQLite")
        sys.exit(1)

    command = sys.argv[1]

    if command == 'migrate':
        print("🔄 Iniciando migração SQLite → PostgreSQL...")
        migrate_data()
    elif command == 'export':
        print("🔄 Iniciando export PostgreSQL → SQLite...")
        export_to_sqlite()
    else:
        print("❌ Comando inválido. Use 'migrate' ou 'export'")