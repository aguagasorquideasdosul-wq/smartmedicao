
"""
✅ TESTE: test_import_apartamentos.py

Testa o script 'import_apartamentos.py' para:
- Importação de apartamentos válidos
- Duplicidade de nome_apto no mesmo prédio
"""

import subprocess
import os

DB_PATH = "test.db"
SCRIPT_PATH = "scripts/import/import_apartamentos.py"
VALID_CSV = "tests/test_data/apartamentos_validos.csv"
DUPLICADO_CSV = "tests/test_data/apartamentos_duplicado.csv"

def rodar_import(caminho_csv, extra_args=""):
    return subprocess.run(
        f"python {SCRIPT_PATH} {caminho_csv} {extra_args}",
        shell=True, text=True, capture_output=True
    )

def test_import_apartamento_valido():
    resultado = rodar_import(VALID_CSV)
    assert "[OK]" in resultado.stdout, "Apartamento válido não foi importado corretamente."

def test_import_apartamento_duplicado():
    resultado = rodar_import(DUPLICADO_CSV)
    assert any(p in resultado.stdout.lower() for p in ["já existe", "ja existe", "duplicado", "[erro]", "[alerta]"]),         "Apartamento duplicado deveria ser rejeitado."

if __name__ == "__main__":
    print("[TESTE] Recriando banco...")
    from tests.test_setup import resetar_banco
    #resetar_banco()

    print("[TESTE] Executando teste com CSV válido de apartamento...")
    test_import_apartamento_valido()

    print("[TESTE] Executando teste com CSV duplicado de apartamento...")
    test_import_apartamento_duplicado()

    print("\n✅ Todos os testes de apartamento concluídos com sucesso.")
