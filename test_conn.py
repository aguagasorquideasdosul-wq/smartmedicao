#!/usr/bin/env python3
"""
Teste direto de conexão PostgreSQL
"""
import psycopg2
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente e substituir variáveis já definidas
load_dotenv(override=True)

# Usar DATABASE_URL do ambiente
conn_string = os.environ.get('DATABASE_URL')

if not conn_string:
    print("❌ DATABASE_URL não definida no ambiente")
    exit(1)

try:
    print("Tentando conectar...")
    conn = psycopg2.connect(conn_string)
    cursor = conn.cursor()
    cursor.execute("SELECT version();")
    version = cursor.fetchone()
    print(f"✅ Conexão OK: {version[0][:50]}...")
    conn.close()
except Exception as e:
    print(f"❌ Erro: {e}")