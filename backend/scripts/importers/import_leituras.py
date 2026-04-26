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
import math

from decimal import Decimal, ROUND_HALF_UP

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

FORCE = '--force' in sys.argv or '--rw' in sys.argv

def verificar_consistencia_leituras(dados, cursor):
    """
    Verifica a consistência dos dados de leituras antes de processá-los.
    Retorna uma lista de problemas encontrados (duplicidades ou inconsistências).
    """
    problemas = []
    duplicados = 0
    for row in dados:
        nome_predio = row['nome_predio'].strip()
        nome_apto = row['nome_apto'].strip()
        tipo = row['tipo'].strip().lower()
        data_leitura = row['data_leitura'].strip()
        mes_ref = datetime.strptime(data_leitura, "%Y-%m-%d").strftime("%Y-%m")

        # Verificar se o prédio existe
        cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
        predio = cursor.fetchone()
        if not predio:
            problemas.append({"status": "erro", "mensagem": f"Prédio '{nome_predio}' não encontrado."})
            continue

        # Verificar se o apartamento existe
        cursor.execute("""
            SELECT id FROM apartamentos
            WHERE predio_id = ? AND UPPER(nome_apto) = UPPER(?)
        """, (predio[0], nome_apto))
        apto = cursor.fetchone()
        if not apto:
            problemas.append({"status": "erro", "mensagem": f"Apartamento '{nome_apto}' não encontrado no prédio '{nome_predio}'."})
            continue

        # Verificar se já existe uma leitura para o mesmo mês, apartamento e tipo
        cursor.execute("""
            SELECT id FROM leituras
            WHERE apto_id = ? AND tipo = ? AND mes_ano = ?
        """, (apto[0], tipo, mes_ref))
        existente = cursor.fetchone()
        if existente:
            problemas.append({"status": "duplicado", "mensagem": f"Leitura já existe para '{nome_apto}' ({tipo}) em {mes_ref}."})
            duplicados += 1

    return duplicados, problemas

def converter_valor(valor):
    """
    Converte um valor para float, lidando com separadores decimais ',' e '.'.
    """
    if isinstance(valor, str):
        # Substituir ',' por '.' se for uma string
        valor = valor.replace(',', '.')
    try:
        # Tentar converter para float
        return float(valor)
    except ValueError:
        raise ValueError(f"Valor inválido: {valor}")

def truncar(valor, casas_decimais):
    """
    Trunca um número decimal para o número especificado de casas decimais.
    """
    fator = 10 ** casas_decimais
    return math.trunc(valor * fator) / fator

def process_row(row, cursor, force=False):
    nome_predio = row['nome_predio'].strip()
    nome_apto = row['nome_apto'].strip()
    tipo = row['tipo'].strip().lower()
    data_leitura = row['data_leitura'].strip()
    valor = converter_valor(row['valor'])
    # Truncar o valor para 1 casa decimal
    valor = round(valor, 2)

    mes_ref = datetime.strptime(data_leitura, "%Y-%m-%d").strftime("%Y-%m")

    cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
    predio = cursor.fetchone()
    if not predio:
        print(f"[ERRO] Prédio '{nome_predio}' não encontrado.")
        return {"status": "error", "message": f"Prédio '{nome_predio}' não encontrado."}

    cursor.execute("""
        SELECT a.id FROM apartamentos a
        WHERE a.predio_id = ? AND UPPER(a.nome_apto) = UPPER(?)
    """, (predio[0], nome_apto))
    apto = cursor.fetchone()
    if not apto:
        print(f"[ERRO] Apartamento '{nome_apto}' não encontrado no prédio '{nome_predio}'.")
        return {"status": "error", "message": f"Apartamento '{nome_apto}' não encontrado no prédio '{nome_predio}'."}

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
        return {"status": "error", "message": f"Medidor ativo não encontrado para '{nome_apto}' ({tipo}) na data {data_leitura}."}

    medidor_id = medidor[0]

    cursor.execute("""
        SELECT id FROM leituras
        WHERE apto_id = ? AND tipo = ? AND mes_ano = ?
    """, (apto_id, tipo, mes_ref))
    existente = cursor.fetchone()

    if existente:
        if force:
            cursor.execute("""
                UPDATE leituras 
                SET medidor_id = ?, data_leitura = ?, valor = ?, apto_id = ?, tipo = ?, mes_ano = ?
                WHERE id = ?
            """, (medidor_id, data_leitura, valor, apto_id, tipo, mes_ref, existente[0]))
            print(f"[ATUALIZADO] Leitura sobrescrita para {nome_apto} ({tipo}) - {mes_ref}.")
            return {"status": "updated", "message": f"Leitura sobrescrita para {nome_apto} ({tipo}) - {mes_ref}."}      
        else:
            print(f"[ALERTA] Leitura já existe para {nome_apto} ({tipo}) em {mes_ref}. Use --force para sobrescrever.")
            return {"status": "duplicado", "message": f"Leitura já existe para {nome_apto} ({tipo}) em {mes_ref}. Use --force para sobrescrever."}  
    else:
        cursor.execute("""
            INSERT INTO leituras (medidor_id, apto_id, tipo, data_leitura, mes_ano, valor)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (medidor_id, apto_id, tipo, data_leitura, mes_ref, valor))
        print(f"[OK] Leitura registrada para {nome_apto} ({tipo}) em {data_leitura}.")
        return {"status": "ok", "message": f"Leitura registrada para {nome_apto} ({tipo}) em {data_leitura}."}  


def import_dados_csv(caminho_csv, force=False):
    """
    Importa dados de um arquivo CSV e retorna um resumo da operação.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Ler os dados do CSV
    with open(caminho_csv, newline='', encoding='utf-8') as csvfile:
        leitor = csv.DictReader(csvfile, delimiter=',')
        dados = list(leitor)

    # Verificar consistência se force for False
    problemas = []
    duplicados = 0
    if not force:
        duplicados, problemas = verificar_consistencia_leituras(dados, cursor)
        if duplicados > 0:
            conn.close()
            return {"status": "alerta", "mensagem": "Problemas encontrados nas leituras.", "problemas": problemas}

    # Processar dados
    resultados = []
    for row in dados:
        resultados.append(process_row(row, cursor, force))

    conn.commit()
    conn.close()

    return {"status": "ok", "mensagem": "Leituras importadas com sucesso.", "importados": resultados}

def import_dados_json(caminho_json, force=False):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    with open(caminho_json, 'r', encoding='utf-8') as f:
        dados = json.load(f)

    resultados = []   
    for linha in dados:
        resultados.append( process_row(linha, cursor, force) )
    conn.commit()
    conn.close()
    return resultados

def import_dados(caminho_arquivo, force=False):
    if caminho_arquivo.endswith(".csv"):
        return import_dados_csv(caminho_arquivo, force)
    elif caminho_arquivo.endswith(".json"):
        return import_dados_json(caminho_arquivo, force)
    else:
        raise ValueError("Formato não suportado. Use .csv ou .json")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python", sys.argv[0], "<arquivo.csv|.json> [--force]")
    else:
        force = '--force' in sys.argv or '--rw' in sys.argv
        import_dados(sys.argv[1], force)
