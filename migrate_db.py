#!/usr/bin/env python3
"""
Executa a migração PostgreSQL diretamente
"""
import psycopg2
import os

# String de conexão
conn_string = 'postgresql://postgres:OrquideasAguaGas48$*@db.dyxmichdnjuzlhnugvud.supabase.co:5432/postgres'

try:
    print("Conectando ao PostgreSQL...")
    conn = psycopg2.connect(conn_string)
    cursor = conn.cursor()

    # Ler o script de migração
    migration_path = os.path.join(os.path.dirname(__file__), 'migration_postgres.sql')
    with open(migration_path, 'r', encoding='utf-8') as f:
        sql_script = f.read()

    print("Executando migração...")
    cursor.execute(sql_script)
    conn.commit()

    print("✅ Migração executada com sucesso!")

    # Verificar se as tabelas foram criadas
    cursor.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    print(f"Tabelas criadas: {[t[0] for t in tables]}")

    conn.close()

except Exception as e:
    print(f"❌ Erro na migração: {e}")