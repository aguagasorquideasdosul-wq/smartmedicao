"""
📄 SCRIPT: import_apartamentos.py

🔹 Objetivo:
Importa apartamentos a partir de um arquivo CSV ou JSON. Suporta múltiplos apartamentos (lista) ou um único (objeto JSON).

📥 Formatos aceitos:
- `.csv`: separador `,`, codificação UTF-8
- `.json`: lista de objetos ou objeto único com os campos:
    - nome_predio
    - nome_apto
    - proprietario
    - email
    - telefone

⚠️ Observações:
- Os nomes de prédios e apartamentos são comparados ignorando maiúsculas/minúsculas.
- O script detecta automaticamente o tipo de arquivo pela extensão.
- Se o apartamento já existir no prédio, a inserção será bloqueada a menos que seja usado --force.

▶️ Modo de execução:
    python import_apartamentos.py caminho/arquivo.csv
    python import_apartamentos.py caminho/arquivo.json [--force]
"""

import sqlite3
import csv
import json
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

def verificar_apartamento_existente(nome_apto, predio_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT predio_id, nome_apto, proprietario, email, telefone FROM apartamentos 
        WHERE UPPER(nome_apto) = UPPER(?) AND predio_id = ?
    """, (nome_apto, predio_id))

    row = cursor.fetchone()
    conn.close()

    if row:
        return {
            "predio_id": row[0],
            "nome_apto": row[1],
            "proprietario": row[2],
            "email": row[3],
            "telefone": row[4]
        }

    return None


import sqlite3
from backend.config import DB_PATH

def inserir_apartamento_dados(data, force=False):
    """
    Insere ou atualiza um apartamento com base nos dados fornecidos.
    Assume que a verificação de existência já foi feita anteriormente.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

        # Verifica se já existe um apartamento com esse nome no mesmo prédio
    cursor.execute("""
        SELECT id FROM apartamentos 
        WHERE predio_id = ? AND UPPER(nome_apto) = UPPER(?)
    """, (data['predio_id'], data['nome_apto'].strip()))
    existente = cursor.fetchone()

    if existente and force:
        # Atualiza apartamento já existente
        cursor.execute("""
            UPDATE apartamentos
            SET proprietario = ?, email = ?, telefone = ?
            WHERE predio_id = ? AND UPPER(nome_apto) = UPPER(?)
        """, (
            data['proprietario'].strip(),
            data.get('email', '').strip(),
            data.get('telefone', '').strip(),
            data['predio_id'],
            data['nome_apto'].strip()
        ))
        mensagem = f"[INFO] Apartamento '{data['nome_apto']}' atualizado com sucesso."
    else:
        # Insere novo apartamento
        cursor.execute("""
            INSERT INTO apartamentos (predio_id, nome_apto, proprietario, email, telefone)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data['predio_id'],
            data['nome_apto'].strip(),
            data.get('proprietario', '').strip(),
            data.get('email', '').strip(),
            data.get('telefone', '').strip()
        ))
        mensagem = f"[OK] Apartamento '{data['nome_apto']}' cadastrado com sucesso."

    conn.commit()
    conn.close()
    return mensagem


def verificar_duplicados(dados, cursor):
    """
    Verifica se há apartamentos duplicados no banco de dados.
    Retorna uma lista de apartamentos já registrados.
    """
    duplicados = []

    for row in dados:
        nome_predio = row['nome_predio'].strip()
        nome_apto = row['nome_apto'].strip()

        # Verificar se o prédio existe
        cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
        row_predio = cursor.fetchone()
        if not row_predio:
            continue  # Ignorar apartamentos cujo prédio não existe
        predio_id = row_predio[0]

        # Verificar se o apartamento já existe
        cursor.execute("""
            SELECT id FROM apartamentos
            WHERE predio_id = ? AND UPPER(nome_apto) = UPPER(?)
        """, (predio_id, nome_apto))
        existente = cursor.fetchone()

        if existente:
            duplicados.append({"nome_predio": nome_predio, "nome_apto": nome_apto})

    return duplicados

def processar_dados(dados, cursor, force=False):
    """
    Processa os dados após a verificação de duplicados.
    Insere ou atualiza os apartamentos no banco de dados.
    """
    resultados = []

    for row in dados:
        nome_predio = row['nome_predio'].strip()
        nome_apto = row['nome_apto'].strip()
        proprietario = row['proprietario'].strip()
        email = row.get('email', '').strip()
        telefone = row.get('telefone', '').strip()

        # Verificar se o prédio existe
        cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
        row_predio = cursor.fetchone()
        if not row_predio:
            resultados.append({"status": "erro", "mensagem": f"Prédio '{nome_predio}' não encontrado."})
            continue
        predio_id = row_predio[0]

        # Verificar se o apartamento já existe
        cursor.execute("""
            SELECT id FROM apartamentos
            WHERE predio_id = ? AND UPPER(nome_apto) = UPPER(?)
        """, (predio_id, nome_apto))
        existente = cursor.fetchone()

        if existente:
            if not force:
                resultados.append({"status": "alerta", "mensagem": f"Apartamento '{nome_apto}' já existe no prédio '{nome_predio}'. Use --force para sobrescrever."})
                continue
            cursor.execute("""
                UPDATE apartamentos
                SET proprietario = ?, email = ?, telefone = ?
                WHERE id = ?
            """, (proprietario, email, telefone, existente[0]))
            resultados.append({"status": "info", "mensagem": f"Apartamento '{nome_apto}' atualizado com sucesso."})
        else:
            cursor.execute("""
                INSERT INTO apartamentos (predio_id, nome_apto, proprietario, email, telefone)
                VALUES (?, ?, ?, ?, ?)
            """, (predio_id, nome_apto, proprietario, email, telefone))
            resultados.append({"status": "ok", "mensagem": f"Apartamento '{nome_apto}' cadastrado com sucesso."})

    return resultados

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

    # Verificar duplicados se force for False
    duplicados = []
    if not force:
        duplicados = verificar_duplicados(dados, cursor)
        if duplicados:
            conn.close()
            return {"status": "alerta", "mensagem": "Apartamentos duplicados encontrados.", "duplicados": duplicados}

    # Processar dados
    resultados = processar_dados(dados, cursor, force)

    conn.commit()
    conn.close()

    return {"status": "ok", "mensagem": "Apartamentos importados com sucesso.", "importados": resultados}


def import_dados_json(caminho_json, force=False):
    """
    Importa dados de um arquivo JSON e retorna um resumo da operação.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Ler os dados do JSON
    with open(caminho_json, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    if isinstance(dados, dict):
        dados = [dados]

    # Verificar duplicados se force for False
    duplicados = []
    if not force:
        duplicados = verificar_duplicados(dados, cursor)
        if duplicados:
            conn.close()
            return {"status": "alerta", "mensagem": "Apartamentos duplicados encontrados.", "duplicados": duplicados}

    # Processar dados
    resultados = processar_dados(dados, cursor, force)

    conn.commit()
    conn.close()

    return {"status": "ok", "mensagens": resultados}


def import_dados(caminho_arquivo, force=False):
    """
    Importa dados de um arquivo CSV ou JSON e retorna um resumo da operação.
    """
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
        caminho = sys.argv[1]
        force = '--force' in sys.argv or '--rw' in sys.argv
        resultado = import_dados(caminho, force)

        if resultado["status"] == "alerta":
            print("\nApartamentos duplicados encontrados:")
            for duplicado in resultado["duplicados"]:
                print(f"- {duplicado['nome_predio']} / {duplicado['nome_apto']}")
        else:
            print("\nResultados do Processamento:")
            for r in resultado["mensagens"]:
                print(f"[{r['status'].upper()}] {r['mensagem']}")
