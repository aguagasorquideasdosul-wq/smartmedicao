"""
📄 SCRIPT: calcular_tarifas.py (modular)

🔹 Objetivo:
Script principal que identifica o método tarifário configurado para o prédio e tipo, e delega o cálculo
para o módulo correspondente localizado na pasta "scripts/metodos".

📥 Parâmetros:
    --mes      (formato YYYY-MM)
    --predio   (nome do prédio)
    --tipo     ("agua" ou "gas")

▶️ Modo de uso:
    python scripts/compute/calcular_tarifas.py --mes 2023-04 --predio "Condomínio Orquídeas do Sul" --tipo agua
"""

import argparse
import sqlite3
import os
import sys
import json
import importlib

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH
from scripts.compute.calcular_consumos import calcular_consumos

def calcular_tarifas(mes, nome_predio, tipo):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
    row = cursor.fetchone()
    if not row:
        print(f"[ERRO] Prédio '{nome_predio}' não encontrado.")
        return {"status": "erro", "mensagem": f"Prédio '{nome_predio}' não encontrado."}
    predio_id = row[0]

    cursor.execute("""
        SELECT COUNT(*) FROM consumos
        JOIN apartamentos a ON a.id = consumos.apto_id
        WHERE mes_ano = ? AND tipo = ? AND a.predio_id = ?
    """, (mes, tipo, predio_id))
    count = cursor.fetchone()[0]
    if count == 0:
        print(f"[INFO] Nenhum consumo encontrado. Calculando antes...")
        calcular_consumos(mes, nome_predio, tipo)

    print("Calcular tarifas iniciado...")
    cursor.execute("""
        SELECT metodo, parametros FROM metodos_prediais
        WHERE predio_id = ? AND tipo = ?
          AND data_inicio <= ? AND (data_fim IS NULL OR data_fim >= ?)
        ORDER BY data_inicio DESC LIMIT 1
    """, (predio_id, tipo, f"{mes}-01", f"{mes}-01"))
    metodo_row = cursor.fetchone()

    if not metodo_row:
        print(f"[ERRO] Método tarifário não encontrado.")
        return {"status": "erro", "mensagem": "Método tarifário não encontrado."}

    metodo, parametros = metodo_row
    parametros = json.loads(parametros or "{}")

    try:
        modulo = importlib.import_module(f"scripts.metodos.{metodo}")
        modulo.aplicar(cursor, predio_id, tipo, mes, parametros)
    except ModuleNotFoundError:
        print(f"[ERRO] Módulo '{metodo}' não encontrado em scripts/metodos.")
        return {"status": "erro", "mensagem": f"Módulo '{metodo}' não encontrado em scripts/metodos."}
    except AttributeError:
        print(f"[ERRO] O módulo '{metodo}' não implementa a função 'aplicar'.")
        return {"status": "erro", "mensagem": f"O módulo '{metodo}' não implementa a função 'aplicar'."}
    conn.commit()
    conn.close()
    print(f"[FINALIZADO] Tarifas aplicadas para {nome_predio}, {tipo}, {mes}.")
    return {"status": "ok", "mensagem": f"Tarifas aplicadas para {nome_predio}, {tipo}, {mes}."}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--mes', required=True)
    parser.add_argument('--predio', required=True)
    parser.add_argument('--tipo', required=True, choices=['agua', 'gas'])
    args = parser.parse_args()

    calcular_tarifas(args.mes, args.predio, args.tipo)
