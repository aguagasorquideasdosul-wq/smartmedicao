"""
📄 SCRIPT: import_leituras.py

🔹 Objetivo:
Importa as leituras mensais a partir de um arquivo CSV ou JSON.

📥 Formatos aceitos:
- `.csv`: separador `,`, codificação UTF-8
- `.json`: lista de objetos com os seguintes campos:
    - nome_predio
    - nome_apto
    - tipo
    - data_leitura (formato YYYY-MM-DD)
    - valor

⚠️ Regras e validações:
- Só pode existir uma leitura por mês, apartamento e tipo.
- Para sobrescrever leituras existentes, use o parâmetro --force.

▶️ Modo de execução:
    python import_leituras.py caminho/arquivo.csv
    python import_leituras.py caminho/arquivo.json --force
"""

import sqlite3
import csv
import json
import sys
import os
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from config import DB_PATH

FORCE = '--force' in sys.argv or '--rw' in sys.argv

def process_row(row, cursor):
    nome_predio = row['nome_predio'].strip()
    nome_apto = row['nome_apto'].strip()
    tipo = row['tipo'].strip().lower()
    data_leitura = row['data_leitura'].strip()
    valor_raw = str(row['valor']).replace(',', '.').replace('"', '')
    valor = float(valor_raw)

    mes_ref = datetime.strptime(data_leitura, "%Y-%m-%d").strftime("%Y-%m")

    cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
    predio = cursor.fetchone()
    if not predio:
        print(f"[ERRO] Prédio '{nome_predio}' não encontrado.")
        return

    cursor.execute("""
        SELECT a.id FROM apartamentos a
        WHERE a.predio_id = ? AND UPPER(a.nome_apto) = UPPER(?)
    """, (predio[0], nome_apto))
    apto = cursor.fetchone()
    if not apto:
        print(f"[ERRO] Apartamento '{nome_apto}' não encontrado no prédio '{nome_predio}'.")
        return

    apto_id = apto[0]

    cursor.execute("""
        SELECT id FROM medidores
        WHERE apto_id = ? AND tipo = ? AND data_instalacao <= ?
        AND (data_remocao IS NULL OR data_remocao >= ?)
        ORDER BY data_instalacao DESC LIMIT 1
    """, (apto_id, tipo, data_leitura, data_leitura))
    medidor = cursor.fetchone()
    if not medidor:
        print(f"[ERRO] Medidor ativo não encontrado para '{nome_apto}' ({tipo}) na data {data_leitura}.")
        return

    medidor_id = medidor[0]

    cursor.execute("""
        SELECT id FROM leituras
        WHERE apto_id = ? AND tipo = ? AND mes_ano = ?
    """, (apto_id, tipo, mes_ref))
    existente = cursor.fetchone()

    if existente:
        if FORCE:
            cursor.execute("""
                UPDATE leituras 
                SET medidor_id = ?, data_leitura = ?, valor = ?, apto_id = ?, tipo = ?, mes_ano = ?
                WHERE id = ?
            """, (medidor_id, data_leitura, valor, apto_id, tipo, mes_ref, existente[0]))
            print(f"[ATUALIZADO] Leitura sobrescrita para {nome_apto} ({tipo}) - {mes_ref}.")
        else:
            print(f"[ALERTA] Leitura já existe para {nome_apto} ({tipo}) em {mes_ref}. Use --force para sobrescrever.")
    else:
        cursor.execute("""
            INSERT INTO leituras (medidor_id, apto_id, tipo, data_leitura, mes_ano, valor)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (medidor_id, apto_id, tipo, data_leitura, mes_ref, valor))
        print(f"[OK] Leitura registrada para {nome_apto} ({tipo}) em {data_leitura}.")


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
    if len(sys.argv) < 2:
        print("Uso: python", sys.argv[0], "<arquivo.csv|.json> [--force]")
    else:
        import_dados(sys.argv[1])
