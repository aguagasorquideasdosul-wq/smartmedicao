"""
📄 SCRIPT: editar_medidor.py

🔹 Objetivo:
Permite editar os dados de um medidor já cadastrado no banco de dados.

📥 Parâmetros aceitos via JSON:
    - id: ID do medidor (obrigatório)
    - tipo: 'agua' ou 'gas'
    - data_instalacao: nova data (opcional)
    - data_remocao: nova data ou null (opcional)
    - leitura_inicial: novo valor (opcional)
    - leitura_final: novo valor ou null (opcional)

⚠️ Observações:
- O script valida conflitos de data com outros medidores ativos no mesmo apartamento e tipo.
- Apenas o campo `id` é obrigatório. Os demais são atualizados se fornecidos.

▶️ Modo de uso:
    python editar_medidor.py data/medidor_editar.json
"""

import sqlite3
import json
import sys
import os
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

def editar_medidor(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        dados = json.load(f)

    if 'id' not in dados:
        print("[ERRO] Campo 'id' do medidor é obrigatório.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT apto_id, tipo FROM medidores WHERE id = ?", (dados['id'],))
    row = cursor.fetchone()
    if not row:
        print(f"[ERRO] Medidor com ID {dados['id']} não encontrado.")
        return

    apto_id, tipo_original = row
    tipo = dados.get('tipo', tipo_original)
    data_instalacao = dados.get('data_instalacao')
    data_remocao = dados.get('data_remocao')
    leitura_inicial = dados.get('leitura_inicial')
    leitura_final = dados.get('leitura_final')

    # Obter os dados atuais
    cursor.execute("SELECT data_instalacao, data_remocao FROM medidores WHERE id = ?", (dados['id'],))
    atual = cursor.fetchone()
    atual_inst = datetime.strptime(atual[0], "%Y-%m-%d")
    atual_rem = datetime.strptime(atual[1], "%Y-%m-%d") if atual[1] else None

    nova_inst = datetime.strptime(data_instalacao, "%Y-%m-%d") if data_instalacao else atual_inst
    nova_rem = datetime.strptime(data_remocao, "%Y-%m-%d") if data_remocao else atual_rem

    # Verificar conflito com outros medidores do mesmo tipo e apto
    cursor.execute("""
        SELECT id, data_instalacao, data_remocao FROM medidores
        WHERE apto_id = ? AND tipo = ? AND id != ?
    """, (apto_id, tipo, dados['id']))
    for m in cursor.fetchall():
        mid, inst, rem = m
        inst = datetime.strptime(inst, "%Y-%m-%d")
        rem = datetime.strptime(rem, "%Y-%m-%d") if rem else None

        if (not rem or not nova_rem or nova_inst <= rem) and (not nova_rem or nova_rem >= inst):
            print(f"[ERRO] Conflito com medidor ID {mid} já cadastrado no mesmo apartamento.")
            conn.close()
            return

    # Montar query de atualização
    campos = []
    valores = []

    if 'tipo' in dados:
        campos.append("tipo = ?")
        valores.append(dados['tipo'])
    if data_instalacao:
        campos.append("data_instalacao = ?")
        valores.append(data_instalacao)
    if 'data_remocao' in dados:
        campos.append("data_remocao = ?")
        valores.append(data_remocao)
    if 'leitura_inicial' in dados:
        campos.append("leitura_inicial = ?")
        valores.append(leitura_inicial)
    if 'leitura_final' in dados:
        campos.append("leitura_final = ?")
        valores.append(leitura_final)

    if campos:
        query = f"UPDATE medidores SET {', '.join(campos)} WHERE id = ?"
        valores.append(dados['id'])
        cursor.execute(query, valores)
        conn.commit()
        print(f"[OK] Medidor ID {dados['id']} atualizado com sucesso.")
    else:
        print("[INFO] Nenhuma alteração fornecida.")

    conn.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python editar_medidor.py caminho/para/arquivo.json")
    else:
        editar_medidor(sys.argv[1])
