"""
📄 SCRIPT: import_predio.py

🔹 Objetivo:
Importa um prédio a partir de um arquivo JSON com os seguintes campos:
    - nome
    - cnpj
    - sindico
    - telefone
    - email (opcional)

⚠️ Se o CNPJ já existir no banco, o script impede a duplicação, a menos que seja usado o argumento --force.

▶️ Modo de uso:
    python import_predio.py data/predio.json
    python import_predio.py data/predio.json --force
"""

import sqlite3
import json
import sys
import os

# Garante que o config seja encontrado
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

# COMMAND LINE
def importar_predio(json_file, force=False):
    """
    Recebe o caminho para um arquivo JSON e processa os dados.
    """
    with open(json_file, 'r', encoding='utf-8') as f:
        dados = json.load(f)

    if( force ):
        msg = inserir_predio_dados(dados, force)
        return msg
    else :
        cnpj = dados.get("cnpj", "").strip()
        nome = dados.get("nome", "").strip()
        val = verificar_predio_existente(cnpj, nome)
        if( val != None):
            return f"[ALERTA] Já existe um prédio com o mesmo CNPJ {cnpj}. Use --force para sobrescrever os dados existentes.\nCadastro existente:\n {val}"
        else:
            msg = inserir_predio_dados(dados, force)
            return msg



# def processar_predio_dict(dados, force=False):
#     """
#     Processa os dados do prédio a partir de um dicionário.
#     """
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()

#     cnpj = dados.get("cnpj", "").strip()
#     nome = dados.get("nome", "").strip()
#     sindico = dados.get("sindico", "").strip()
#     telefone = dados.get("telefone", "").strip()
#     email = dados.get("email", "").strip()

#     if not cnpj or not nome or not sindico:
#         conn.close()
#         return "[ERRO] Campos obrigatórios ausentes: 'nome', 'cnpj' e 'sindico'."

#     cursor.execute("SELECT id FROM predios WHERE cnpj = ?", (cnpj,))
#     existente = cursor.fetchone()

#     if existente and not force:
#         conn.close()
#         return f"[ALERTA] Já existe um prédio com CNPJ {cnpj}. Use --force para sobrescrever os dados existentes."

#     if existente and force:
#         cursor.execute("""
#             UPDATE predios
#             SET nome = ?, sindico = ?, telefone = ?, email = ?
#             WHERE cnpj = ?
#         """, (nome, sindico, telefone, email, cnpj))
#         mensagem = f"[INFO] Prédio com CNPJ {cnpj} atualizado com sucesso."
#     else:
#         cursor.execute("""
#             INSERT INTO predios (nome, cnpj, sindico, telefone, email)
#             VALUES (?, ?, ?, ?, ?)
#         """, (nome, cnpj, sindico, telefone, email))
#         mensagem = f"[OK] Prédio '{nome}' cadastrado com sucesso."

#     conn.commit()
#     conn.close()
#     return mensagem

# API

def verificar_predio_existente(cnpj, nome):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT nome, cnpj, sindico, telefone, email
        FROM predios
        WHERE cnpj = ? OR UPPER(nome) = UPPER(?)
    """, (cnpj, nome))

    row = cursor.fetchone()
    conn.close()

    if row:
        return {
            "nome": row[0],
            "cnpj": row[1],
            "sindico": row[2],
            "telefone": row[3],
            "email": row[4]
        }

    return None


def inserir_predio_dados(dados, force=False):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM predios WHERE cnpj = ?", (dados['cnpj'],))
    existente = cursor.fetchone()

    if existente and force:
        cursor.execute("""
            UPDATE predios SET nome = ?, sindico = ?, telefone = ?, email = ?
            WHERE cnpj = ?
        """, (dados['nome'], dados['sindico'], dados['telefone'], dados.get('email'), dados['cnpj']))
        mensagem = f"[INFO] Prédio com CNPJ {dados['cnpj']} atualizado com sucesso."
    else:
        cursor.execute("""
            INSERT INTO predios (nome, cnpj, sindico, telefone, email)
            VALUES (?, ?, ?, ?, ?)
        """, (dados['nome'], dados['cnpj'], dados['sindico'], dados['telefone'], dados.get('email')))
        mensagem = f"[OK] Prédio '{dados['nome']}' cadastrado com sucesso."

    conn.commit()
    conn.close()
    return mensagem


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Uso: python import_predio.py <arquivo_json> [--force]")
    else:
        caminho_json = sys.argv[1]
        force_flag = '--force' in sys.argv or '--rw' in sys.argv
        resultado = importar_predio(caminho_json, force=force_flag)
        print(resultado)