"""
📄 SCRIPT: import_tarifas.py

🔹 Objetivo:
Importa faixas tarifárias segmentadas (por faixa de consumo) de água/gás por prédio a partir de CSV ou JSON.

📥 Formatos aceitos:
- `.csv`: separador `,`
- `.json`: lista de objetos ou objeto único com:
    - nome_predio
    - tipo
    - data_inicio
    - data_fim (opcional)
    - faixa_inicio
    - faixa_fim
    - preco
    - acumulado

⚠️ Regras de validação:
- Para o mesmo prédio e tipo, os períodos de vigência (data_inicio a data_fim) **não podem se sobrepor**.
- Faixas tarifárias dentro da mesma vigência **não podem se sobrepor**.
- Se houver qualquer erro, nenhuma linha será cadastrada.

▶️ Modo de uso:
    python import_tarifas.py data/tarifas.csv
    python import_tarifas.py data/tarifas.json
"""

import sqlite3
import csv
import json
import sys
import os
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

def datas_sobrepoem(d1_ini, d1_fim, d2_ini, d2_fim):
    if not d1_fim: d1_fim = datetime.max
    if not d2_fim: d2_fim = datetime.max
    return d1_ini <= d2_fim and d2_ini <= d1_fim

def faixas_sobrepoem(f1_ini, f1_fim, f2_ini, f2_fim):
    return f1_ini < f2_fim and f2_ini < f1_fim

def agrupar_por_vigencia(registros):
    grupos = {}
    for r in registros:
        chave = (r['predio_id'], r['tipo'], r['data_inicio'], r['data_fim'])
        grupos.setdefault(chave, []).append(r)
    return grupos

def validar_tarifas(dados, cursor):
    erros = []
    registros = []

    for i, row in enumerate(dados):
        try:
            nome_predio = row['nome_predio'].strip()
            tipo = row['tipo'].strip().lower()
            data_inicio = row['data_inicio'].strip()
            data_fim = row.get('data_fim', '').strip() or None
            faixa_inicio = float(str(row['faixa_inicio']).replace(',', '.'))
            faixa_fim = float(str(row['faixa_fim']).replace(',', '.'))
            preco = float(str(row['preco']).replace(',', '.'))
            acumulado = float(str(row.get('acumulado', '0')).replace(',', '.'))

            dt_ini = datetime.strptime(data_inicio, "%Y-%m-%d")
            dt_fim = datetime.strptime(data_fim, "%Y-%m-%d") if data_fim else None

            cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
            predio = cursor.fetchone()
            if not predio:
                erros.append(f"[ERRO] Linha {i+1}: Prédio '{nome_predio}' não encontrado.")
                continue
            predio_id = predio[0]

            # Validar sobreposição de vigência no banco
            cursor.execute("""
                SELECT data_inicio, data_fim FROM tarifas
                WHERE predio_id = ? AND tipo = ?
                GROUP BY data_inicio, data_fim
            """, (predio_id, tipo))
            for d_ini, d_fim in cursor.fetchall():
                d_ini = datetime.strptime(d_ini, "%Y-%m-%d")
                d_fim = datetime.strptime(d_fim, "%Y-%m-%d") if d_fim else None
                if datas_sobrepoem(dt_ini, dt_fim, d_ini, d_fim):
                    erros.append(f"[ERRO] Linha {i+1}: Conflito de vigência com tarifa existente ({d_ini.date()} a {(d_fim.date() if d_fim else 'atual')}).")
                    break

            registros.append({
                'predio_id': predio_id,
                'tipo': tipo,
                'data_inicio': data_inicio,
                'data_fim': data_fim,
                'faixa_inicio': faixa_inicio,
                'faixa_fim': faixa_fim,
                'preco': preco,
                'acumulado': acumulado
            })

        except Exception as e:
            erros.append(f"[ERRO] Linha {i+1}: {e}")

    # Validar sobreposição entre as faixas da mesma vigência no arquivo
    grupos = agrupar_por_vigencia(registros)
    for (predio_id, tipo, data_ini, data_fim), faixas in grupos.items():
        for i in range(len(faixas)):
            for j in range(i+1, len(faixas)):
                f1 = faixas[i]
                f2 = faixas[j]
                if faixas_sobrepoem(f1['faixa_inicio'], f1['faixa_fim'], f2['faixa_inicio'], f2['faixa_fim']):
                    erros.append(f"[ERRO] Faixas sobrepostas em vigência {data_ini} a {data_fim or 'atual'} para tipo '{tipo}' no mesmo prédio.")
                    break

    return erros, registros

def cadastrar_tarifas(registros):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    for r in registros:
        cursor.execute("""
            INSERT INTO tarifas (
                predio_id, tipo, data_inicio, data_fim,
                faixa_inicio, faixa_fim, preco, acumulado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r['predio_id'], r['tipo'], r['data_inicio'], r['data_fim'],
            r['faixa_inicio'], r['faixa_fim'], r['preco'], r['acumulado']
        ))
        print(f"[OK] Tarifa cadastrada para prédio ID {r['predio_id']} ({r['tipo']}).")
    conn.commit()
    conn.close()

def import_dados_csv(caminho):
    with open(caminho, newline='', encoding='utf-8') as csvfile:
        leitor = csv.DictReader(csvfile, delimiter=',')
        dados = list(leitor)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    erros, registros = validar_tarifas(dados, cursor)
    if erros:
        for erro in erros:
            print(erro)
        print("[ABORTADO] Nenhuma tarifa foi cadastrada.")
    else:
        cadastrar_tarifas(registros)

def import_dados_json(caminho):
    with open(caminho, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    if isinstance(dados, dict):
        dados = [dados]
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    erros, registros = validar_tarifas(dados, cursor)
    if erros:
        for erro in erros:
            print(erro)
        print("[ABORTADO] Nenhuma tarifa foi cadastrada.")
    else:
        cadastrar_tarifas(registros)

def import_dados(caminho):
    if caminho.endswith(".csv"):
        import_dados_csv(caminho)
    elif caminho.endswith(".json"):
        import_dados_json(caminho)
    else:
        raise ValueError("Formato não suportado. Use .csv ou .json")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python import_tarifas.py <arquivo.csv|.json>")
    else:
        import_dados(sys.argv[1])
