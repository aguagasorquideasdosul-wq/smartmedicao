"""
📄 SCRIPT: importar_contas.py (com verificação e suporte a --override)

🔹 Objetivo:
Importa as contas prediais mensais a partir de um arquivo CSV ou JSON, com verificação de duplicidade
e possibilidade de sobrescrever registros com o parâmetro --override.

📥 Formatos aceitos:
- .csv: separador ";", codificação UTF-8
- .json: lista de objetos

▶️ Modo de execução:
    python importar_contas.py caminho/arquivo.csv
    python importar_contas.py caminho/arquivo.json --override
"""

import sqlite3
import csv
import json
import sys
import os

from decimal import Decimal, ROUND_HALF_UP

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

override = "--override" in sys.argv
if override:
    sys.argv.remove("--override")

def process_row(row, cursor):
    nome_predio = row['nome_predio'].strip()
    tipo = row['tipo'].strip().lower()
    mes_ano = row['mes_ano'].strip()
    valor_total = float(str(row['valor_total']).replace(',', '.'))
    leitura_anterior = float(str(row['leitura_anterior']).replace(',', '.'))
    leitura_atual = float(str(row['leitura_atual']).replace(',', '.'))
    volume_faturado = float(str(row['volume_faturado']).replace(',', '.'))
    volume_residual = float(str(row.get('volume_residual', '0')).replace(',', '.'))
    observacao = row.get('observacao', '').strip()

    cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
    predio = cursor.fetchone()
    if not predio:
        print(f"[ERRO] Prédio '{nome_predio}' não encontrado.")
        return

    predio_id = predio[0]

    cursor.execute("""
        SELECT COUNT(*) FROM contas_prediais
        WHERE predio_id = ? AND tipo = ? AND mes_ano = ?
    """, (predio_id, tipo, mes_ano))
    count = cursor.fetchone()[0]

    if count > 0 and not override:
        print(f"[ERRO] Conta já registrada para '{nome_predio}', tipo '{tipo}', mês '{mes_ano}'. Use --override para sobrescrever.")
        return
    elif count > 0 and override:
        cursor.execute("""
            DELETE FROM contas_prediais
            WHERE predio_id = ? AND tipo = ? AND mes_ano = ?
        """, (predio_id, tipo, mes_ano))
        print(f"[INFO] Conta anterior removida para sobrescrever: '{nome_predio}', {tipo}, {mes_ano}")

    cursor.execute("""
        INSERT INTO contas_prediais (
            predio_id, tipo, mes_ano, valor_total, leitura_anterior,
            leitura_atual, volume_faturado, volume_residual, observacao
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (predio_id, tipo, mes_ano, round(valor_total,2), leitura_anterior,
          leitura_atual, volume_faturado, volume_residual, observacao))
    print(f"[OK] Conta registrada para '{nome_predio}' ({mes_ano}, {tipo}).")

def import_dados_csv(caminho_csv):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    with open(caminho_csv, newline='', encoding='utf-8') as csvfile:
        leitor = csv.DictReader(csvfile, delimiter=',')
        for linha in leitor:
            process_row(linha, cursor)
    conn.commit()
    conn.close()

def import_dados_json(caminho_json):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    with open(caminho_json, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    for linha in dados:
        process_row(linha, cursor)
    conn.commit()
    conn.close()

def import_dados(caminho_arquivo):
    if caminho_arquivo.endswith(".csv"):
        import_dados_csv(caminho_arquivo)
    elif caminho_arquivo.endswith(".json"):
        import_dados_json(caminho_arquivo)
    else:
        raise ValueError("Formato não suportado. Use .csv ou .json")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python", sys.argv[0], "<arquivo.csv|.json> [--override]")
    else:
        import_dados(sys.argv[1])
