"""
🔧 TEST SETUP: test_setup.py

Este script inicializa um banco de dados SQLite de testes chamado 'test.db',
criando todas as tabelas com base no schema definido em 'database.py'.
"""

import os
import sqlite3
import sys

# Adiciona a raiz do projeto ao sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from database import criar_tabelas  # usa a nova função refatorada

DB_TEST_PATH = "test.db"

def resetar_banco():
    if os.path.exists(DB_TEST_PATH):
        os.remove(DB_TEST_PATH)
    conn = sqlite3.connect(DB_TEST_PATH)
    criar_tabelas(conn)
    conn.close()

if __name__ == "__main__":
    resetar_banco()
    print("[OK] Banco de testes criado com sucesso.")
