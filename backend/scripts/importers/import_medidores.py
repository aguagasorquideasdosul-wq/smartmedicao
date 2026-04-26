"""
📄 SCRIPT: import_medidores.py

🔹 Objetivo:
Importa medidores de água/gás a partir de um arquivo CSV ou JSON.
Suporta múltiplos ou único medidor (lista de objetos ou objeto único no JSON).

📥 Formatos aceitos:
- `.csv`: separador `,`, codificação UTF-8
- `.json`: objeto único ou lista com campos:
    - nome_predio
    - nome_apto
    - tipo (agua/gas)
    - data_instalacao
    - data_remocao (opcional)
    - leitura_inicial
    - leitura_final (opcional)

⚠️ Regras de validação:
- Um apartamento não pode ter dois medidores do mesmo tipo ativos simultaneamente.
- As datas de instalação/remoção não podem se sobrepor.
- Todos os medidores devem estar válidos antes de qualquer cadastro ser feito.

▶️ Modo de execução:
    python import_medidores.py data/medidores.csv
    python import_medidores.py data/medidores.json
"""

import sqlite3
import csv
import json
import sys
import os
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

def buscar_apto_id(predio_id, nome_apto):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id FROM apartamentos
        WHERE predio_id = ? AND UPPER(nome_apto) = UPPER(?)
    """, (predio_id, nome_apto))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def verificar_medidor_existente(apto_id, tipo, data_instalacao, data_remocao=None):
    """
    Verifica se já existe um medidor do mesmo tipo (água/gás) ativo ou com intervalo de datas
    sobreposto para o mesmo apartamento.

    A sobreposição ocorre se:
    - a data_instalacao do novo medidor estiver dentro do intervalo de outro já cadastrado
    - OU a data_remocao (se fornecida) sobrepuser com algum outro
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    query = """
        SELECT id, data_instalacao, data_remocao
        FROM medidores
        WHERE apto_id = ? AND tipo = ?
            AND (
                (IFNULL(?, '9999-12-31') > data_instalacao) AND
                (data_remocao IS NULL OR ? <= data_remocao)
            )
    """
    cursor.execute(query, (apto_id, tipo, data_remocao or '9999-12-31', data_instalacao))
    row = cursor.fetchone()
    conn.close()

    if row:
        return {
            "id": row[0],
            "data_instalacao": row[1],
            "data_remocao": row[2]
        }
    return None

import sqlite3
from backend.config import DB_PATH
from backend.scripts.importers.import_medidores import verificar_medidor_existente

def inserir_medidor_dados(dados):
    """
    Insere um novo medidor no banco de dados, ou atualiza se já existir (quando `force=True`).
    Realiza verificação de sobreposição de datas para garantir que não existam dois medidores
    do mesmo tipo ativos no mesmo intervalo de tempo para o mesmo apartamento.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    predio_id = dados["predio_id"]
    nome_apto = dados["nome_apto"].strip()
    tipo = dados["tipo"].lower()
    data_instalacao = dados["data_instalacao"]
    data_remocao = dados.get("data_remocao")
    leitura_inicial = dados.get("leitura_inicial", 0)
    leitura_final = dados.get("leitura_final")

    print(f"Verificando medidor para o apartamento '{nome_apto}' no prédio ID {predio_id}...")
    print(f"Tipo: {tipo}, Data de instalação: {data_instalacao}, Data de remoção: {data_remocao}")
    apto_id = buscar_apto_id(predio_id, nome_apto)
    if not apto_id:
        return {"erro": f"Apartamento '{nome_apto}' não encontrado no prédio ID {predio_id}"}
    
    # Verificar sobreposição de datas com outro medidor do mesmo tipo
    conflito = verificar_medidor_existente(apto_id, tipo, data_instalacao, data_remocao)
    if conflito:
        conn.close()
        return {
            "status": "erro",
            "mensagem": (
                f"Já existe um medidor ativo ou sobreposto (ID {conflito['id']}) "
                f"com intervalo entre {conflito['data_instalacao']} e {conflito['data_remocao'] or 'indefinido'}."
            )
        }

    # Inserir novo medidor
    cursor.execute("""
        INSERT INTO medidores (apto_id, tipo, data_instalacao, data_remocao, leitura_inicial, leitura_final)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (apto_id, tipo, data_instalacao, data_remocao, round(leitura_inicial,2), round(leitura_final,2)))

    conn.commit()
    conn.close()
    return {
        "status": "ok",
        "mensagem": f"Medidor de {tipo} cadastrado com sucesso para o apartamento {apto_id}."
    }



def validar_medidores(dados, cursor):
    erros = []
    registros = []

    for i, row in enumerate(dados):
        try:
            nome_predio = row['nome_predio'].strip()
            nome_apto = row['nome_apto'].strip()
            tipo = row['tipo'].strip().lower()
            data_instalacao = row['data_instalacao'].strip()
            data_remocao = row.get('data_remocao', '').strip() or None
            leitura_inicial = float(str(row.get('leitura_inicial', '0')).replace(',', '.'))
            leitura_final = row.get('leitura_final')
            leitura_final = float(str(leitura_final).replace(',', '.')) if leitura_final else None

            cursor.execute("SELECT id FROM predios WHERE UPPER(nome) = UPPER(?)", (nome_predio,))
            predio = cursor.fetchone()
            if not predio:
                erros.append(f"[ERRO] Linha {i+1}: Prédio '{nome_predio}' não encontrado.")
                continue

            cursor.execute("""
                SELECT a.id FROM apartamentos a
                WHERE a.predio_id = ? AND UPPER(a.nome_apto) = UPPER(?)
            """, (predio[0], nome_apto))
            apto = cursor.fetchone()
            if not apto:
                erros.append(f"[ERRO] Linha {i+1}: Apartamento '{nome_apto}' não encontrado no prédio '{nome_predio}'.")
                continue

            # Verificar sobreposição de datas
            cursor.execute("""
                SELECT data_instalacao, data_remocao FROM medidores
                WHERE apto_id = ? AND tipo = ?
            """, (apto[0], tipo))
            existentes = cursor.fetchall()

            nova_ini = datetime.strptime(data_instalacao, "%Y-%m-%d")
            nova_fim = datetime.strptime(data_remocao, "%Y-%m-%d") if data_remocao else None

            for inst, rem in existentes:
                inst = datetime.strptime(inst, "%Y-%m-%d")
                rem = datetime.strptime(rem, "%Y-%m-%d") if rem else None

                # checa sobreposição
                if (not rem or not nova_fim or nova_ini <= rem) and (not nova_fim or nova_fim >= inst):
                    erros.append(f"[ERRO] Linha {i+1}: Conflito com outro medidor '{tipo}' já cadastrado no mesmo apartamento.")
                    break

            registros.append((apto[0], tipo, data_instalacao, data_remocao, leitura_inicial, leitura_final))

        except Exception as e:
            erros.append(f"[ERRO] Linha {i+1}: {e}")

    return erros, registros

def cadastrar_medidores(registros):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    count = 0
    for r in registros:
        cursor.execute("""
            INSERT INTO medidores (apto_id, tipo, data_instalacao, data_remocao, leitura_inicial, leitura_final)
            VALUES (?, ?, ?, ?, ?, ?)
        """, r)
        print(f"[OK] Medidor '{r[1]}' cadastrado para apto_id {r[0]}.")
        count += 1

    conn.commit()
    conn.close()
    return{"status": "ok", "mensagem": f"{count} medidores cadastrados com sucesso."}   

def import_dados_csv(caminho_csv):
    with open(caminho_csv, newline='', encoding='utf-8') as csvfile:
        leitor = csv.DictReader(csvfile, delimiter=',')
        dados = list(leitor)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    erros, registros = validar_medidores(dados, cursor)
    if erros:
        for erro in erros:
            print(erro)
        print("[ABORTADO] Nenhum medidor foi cadastrado. Corrija os erros acima.")
        return {"status": "erro", "mensagem": "Erros detectdos ao cadastrar medidores.", "erros": erros}
    else:
        return cadastrar_medidores(registros)

def import_dados_json(caminho_json):
    with open(caminho_json, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    if isinstance(dados, dict):
        dados = [dados]
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    erros, registros = validar_medidores(dados, cursor)
    if erros:
        for erro in erros:
            print(erro)
        print("[ABORTADO] Nenhum medidor foi cadastrado. Corrija os erros acima.")
        return {"status": "erro", "mensagem": "Erros detectdos ao cadastrar medidores.", "erros": erros}
    else:
        return cadastrar_medidores(registros)

def import_dados(caminho_arquivo):
    if caminho_arquivo.endswith(".csv"):
        return import_dados_csv(caminho_arquivo)
    elif caminho_arquivo.endswith(".json"):
        return import_dados_json(caminho_arquivo)
    else:
        raise ValueError("Formato não suportado. Use .csv ou .json")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python", sys.argv[0], "<arquivo.csv|.json>")
    else:
        import_dados(sys.argv[1])
