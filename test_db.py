#!/usr/bin/env python3
"""
Script para testar a migração do banco de dados
"""
import os
import sys

# Adicionar o diretório backend ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_postgres_connection():
    """Testa a conexão com PostgreSQL se DATABASE_URL estiver definida"""
    from config import DB_TYPE, DB_PATH

    if DB_TYPE == 'postgresql':
        try:
            from database_postgres import get_connection  # type: ignore
            print(f"ℹ️ DATABASE_URL detectada, tentando conectar ao PostgreSQL...")
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            version = cursor.fetchone()
            print(f"✅ Conexão PostgreSQL OK: {version[0][:50]}...")
            conn.close()
            return True
        except Exception as e:
            error_msg = str(e)
            print(f"❌ Erro na conexão PostgreSQL: {e}")
            
            # Fornecer dicas úteis baseadas no tipo de erro
            if "Connection timed out" in error_msg or "timeout" in error_msg.lower():
                print("\n💡 DICA: Erro de timeout - verifique:")
                print("   1. Se o IP desta máquina está autorizado no Supabase")
                print("   2. Vá para: Supabase > Settings > Database > Network > IPv4 Insert New")
                print("   3. Se precisa de acesso de qualquer lugar: adicione 0.0.0.0/0")
            elif "connection refused" in error_msg.lower():
                print("\n💡 DICA: Conexão recusada - verifique:")
                print("   1. Se a senha está correta")
                print("   2. Se o host (db.dyxmichdnjuzlhnugvud.supabase.co) está correto")
            
            return False
    else:
        print("ℹ️ DATABASE_URL não definida, usando SQLite (modo desenvolvimento)")
        from database import init_db
        init_db()
        print("✅ Banco SQLite inicializado")
        return True

if __name__ == "__main__":
    print("🧪 Testando configuração do banco de dados...")
    success = test_postgres_connection()

    if success:
        print("🎉 Configuração OK! Pronto para deploy.")
    else:
        print("❌ Problemas na configuração. Verifique as variáveis de ambiente.")