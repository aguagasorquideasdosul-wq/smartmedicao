
"""
✅ TESTE: test_import_medidores.py

Testa o script 'import_medidores.py' para:
- Importação de medidores válidos
- Conflito de datas entre medidores do mesmo tipo
"""

import subprocess
import os

DB_PATH = "test.db"
SCRIPT_PATH = "scripts/import/import_medidores.py"
VALID_CSV = "tests/test_data/medidores_validos.csv"
CONFLITO_CSV = "tests/test_data/medidores_conflito.csv"

def rodar_import(caminho_csv, extra_args=""):
    return subprocess.run(
        f"python {SCRIPT_PATH} {caminho_csv} {extra_args}",
        shell=True, text=True, capture_output=True
    )

def test_import_medidores_validos():
    resultado = rodar_import(VALID_CSV)
    assert "[OK]" in resultado.stdout, "Medidores válidos não foram importados corretamente."

def test_import_medidores_conflitantes():
    resultado = rodar_import(CONFLITO_CSV)
    assert any(p in resultado.stdout.lower() for p in ["conflito", "erro", "sobreposição"]),         "Conflito de medidores não foi detectado."

if __name__ == "__main__":
    print("[TESTE] Recriando banco...")
    from tests.test_setup import resetar_banco
    #resetar_banco()

    print("[TESTE] Executando teste com CSV válido de medidores...")
    test_import_medidores_validos()

    print("[TESTE] Executando teste com CSV com conflitos...")
    test_import_medidores_conflitantes()

    print("\n✅ Todos os testes de medidores concluídos com sucesso.")
