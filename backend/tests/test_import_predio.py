"""
✅ TESTE: test_import_predio.py

Este teste verifica se o script 'import_predio.py' importa corretamente um prédio
usando um JSON válido. Também testa se a verificação de CNPJ duplicado está funcionando.
"""

import subprocess
import os
import sqlite3

DB_PATH = "test.db"
SCRIPT_PATH = "scripts/import/import_predio.py"
VALID_JSON = "tests/test_data/predio_valido.json"
DUPLICADO_JSON = "tests/test_data/predio_duplicado.json"

def rodar_import(caminho_json, extra_args=""):
    return subprocess.run(
        f"python {SCRIPT_PATH} {caminho_json} {extra_args}",
        shell=True, text=True, capture_output=True
    )

def test_import_predio_valido():
    resultado = rodar_import(VALID_JSON)
    assert "[OK]" in resultado.stdout, "Prédio válido não foi importado corretamente."

def test_import_predio_duplicado():
    resultado = rodar_import(DUPLICADO_JSON)
    assert any(p in resultado.stdout.lower() for p in ["[erro]", "[alerta]", "já existe", "ja existe", "existe"]), \
    "Prédio duplicado deveria ser rejeitado."

if __name__ == "__main__":
    print("[TESTE] Recriando banco...")
    from tests.test_setup import resetar_banco
    resetar_banco()

    print("[TESTE] Executando teste com JSON válido...")
    test_import_predio_valido()

    print("[TESTE] Executando teste com JSON duplicado...")
    test_import_predio_duplicado()

    print("\n✅ Todos os testes concluídos com sucesso.")
