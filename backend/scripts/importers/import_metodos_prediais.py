"""
📄 SCRIPT: importar_metodos_prediais.py

🔹 Objetivo:
Importa os métodos tarifários vigentes por prédio a partir de um arquivo CSV ou JSON.

📥 Formatos aceitos:
- `.csv`: separador `;`, codificação UTF-8
- `.json`: lista de objetos com os seguintes campos:

    - nome_predio
    - tipo
    - metodo
    - parametros
    - data_inicio
    - data_fim

⚠️ Regras de validação:
- Para o mesmo prédio e tipo, os períodos de vigência não podem se sobrepor.
- Datas de fim ausentes representam vigência indefinida/atual.
- Se houver conflitos, nenhum método será cadastrado.

▶️ Modo de execução:
    python importar_metodos_prediais.py caminho/arquivo.csv
    python importar_metodos_prediais.py caminho/arquivo.json
"""

import sqlite3
import csv
import json
import sys
import os
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

def datas_sobrepoem(ini1, fim1, ini2, fim2):
    if not fim1:
        fim1 = datetime.max
    if not fim2:
        fim2 = datetime.max
    return ini1 <= fim2 and ini2 <= fim1

def validar_linhas(dados, cursor):
    erros = []
    registros = []

    for i, row in enumerate(dados):
        try:
            nome_predio = row['nome_predio'].strip()
            tipo = row['tipo'].strip().lower()
            metodo = row['metodo'].strip().lower()
            parametros = parametros = json.dumps(row['parametros']) if isinstance(row['parametros'], dict) else json.dumps(json.loads(row['parametros'].strip()))
#json.dumps(json.loads(row['parametros'].strip()))
            data_inicio = row['data_inicio'].strip()
            data_fim = row.get('data_fim', '').strip() or None

            dt_ini = datetime.strptime(data_inicio, "%Y-%m-%d")
            dt_fim = datetime.strptime(data_fim, "%Y-%m-%d") if data_fim else None

            cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
            predio = cursor.fetchone()
            if not predio:
                erros.append(f"[ERRO] Linha {i+1}: Prédio '{nome_predio}' não encontrado.")
                continue
            predio_id = predio[0]

            # verificar conflitos no banco
            cursor.execute("""
                SELECT data_inicio, data_fim FROM metodos_prediais
                WHERE predio_id = ? AND tipo = ?
            """, (predio_id, tipo))
            for ini_banco, fim_banco in cursor.fetchall():
                ini_banco = datetime.strptime(ini_banco, "%Y-%m-%d")
                fim_banco = datetime.strptime(fim_banco, "%Y-%m-%d") if fim_banco else None
                if datas_sobrepoem(dt_ini, dt_fim, ini_banco, fim_banco):
                    erros.append(f"[ERRO] Linha {i+1}: Sobreposição de vigência com método existente ({ini_banco.date()} a {(fim_banco.date() if fim_banco else 'atual')})")
                    break

            registros.append((predio_id, tipo, metodo, parametros, data_inicio, data_fim))

        except Exception as e:
            erros.append(f"[ERRO] Linha {i+1}: {e}")

    return erros, registros

def importar_metodos(dados):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    erros, registros = validar_linhas(dados, cursor)
    if erros:
        for erro in erros:
            print(erro)
        print("[ABORTADO] Nenhum método foi cadastrado devido a conflitos.")
        conn.close()
        return

    for r in registros:
        cursor.execute("""
            INSERT INTO metodos_prediais (
                predio_id, tipo, metodo, parametros, data_inicio, data_fim
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, r)
        print(f"[OK] Método '{r[2]}' registrado para prédio ID {r[0]} ({r[1]}).")

    conn.commit()
    conn.close()

def import_dados_csv(caminho):
    with open(caminho, newline='', encoding='utf-8') as csvfile:
        leitor = csv.DictReader(csvfile, delimiter=';')
        dados = list(leitor)
    importar_metodos(dados)

def import_dados_json(caminho):
    with open(caminho, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    if isinstance(dados, dict):
        dados = [dados]
    importar_metodos(dados)

def import_dados(caminho):
    if caminho.endswith(".csv"):
        import_dados_csv(caminho)
    elif caminho.endswith(".json"):
        import_dados_json(caminho)
    else:
        raise ValueError("Formato não suportado. Use .csv ou .json")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python importar_metodos_prediais.py <arquivo.csv|.json>")
    else:
        import_dados(sys.argv[1])
