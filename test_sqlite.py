#!/usr/bin/env python3
"""
Script para testar a conexão SQLite local
"""
import os
import sys

# Adicionar o diretório backend ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_sqlite_connection():
    """Testa a conexão com SQLite local"""
    from config import DB_TYPE, DB_PATH

    print(f"ℹ️ Tipo de banco: {DB_TYPE}")
    print(f"ℹ️ Caminho do banco: {DB_PATH}")

    if DB_TYPE == 'sqlite':
        try:
            import sqlite3
            print("🔍 Testando conexão SQLite...")
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT sqlite_version();")
            version = cursor.fetchone()
            print(f"✅ Conexão SQLite OK: SQLite {version[0]}")

            # Verificar se as tabelas existem
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            table_names = [table[0] for table in tables]
            print(f"📋 Tabelas encontradas: {len(table_names)}")
            for table in table_names[:5]:  # Mostrar primeiras 5
                print(f"   - {table}")

            conn.close()
            return True
        except Exception as e:
            print(f"❌ Erro na conexão SQLite: {e}")
            return False
    else:
        print("⚠️ Não está usando SQLite local")
        return False

def test_app_import():
    """Testa se a aplicação importa corretamente"""
    try:
        print("🔍 Testando importação da aplicação...")
        from app.app import app
        print("✅ Aplicação importada com sucesso")
        return True
    except Exception as e:
        print(f"❌ Erro ao importar aplicação: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testando configuração SQLite local\n")

    success = True
    success &= test_sqlite_connection()
    print()
    success &= test_app_import()

    if success:
        print("\n🎉 Todos os testes passaram! Pronto para usar SQLite local.")
    else:
        print("\n❌ Alguns testes falharam. Verifique a configuração.")