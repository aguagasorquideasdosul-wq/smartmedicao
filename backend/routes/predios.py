from flask import Blueprint, request, jsonify, session
import os
import sys
import traceback
import sqlite3

# Importa caminho do banco
from config import DB_PATH

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'importers')))
from backend.scripts.importers.import_predio import verificar_predio_existente, inserir_predio_dados

bp_predios = Blueprint('bp_predios', __name__, url_prefix='/api/predios')

@bp_predios.route('/cadastrar', methods=['POST'])
def cadastrar_predio():
    try:
        data = request.json
        if not data:
            return jsonify({"status": "erro", "mensagem": "Dados JSON não recebidos"}), 400

        force = data.pop("force", False)
        cnpj = data.get("cnpj")
        nome = data.get("nome")

        existente = verificar_predio_existente(cnpj, nome)
        if existente and not force:
            return jsonify({
                "status": "duplicado",
                "mensagem": f"Já existe um prédio com o mesmo nome ou CNPJ.",
                "dados_existentes": existente
            }), 409

        mensagem = inserir_predio_dados(data, force=force)
        return jsonify({"status": "ok", "mensagem": mensagem}), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "erro", "mensagem": str(e)}), 500



@bp_predios.route('/listar', methods=['GET'])
def listar_predios():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if session.get('role') == 'admin':
        cursor.execute("SELECT id, nome, cnpj, sindico, telefone, email FROM predios")
    elif session.get('role') in ('admin_predio', 'morador'):
        allowed_ids = session.get('predio_ids', [])
        if not allowed_ids:
            conn.close()
            return jsonify([])
        placeholders = ','.join(['?'] * len(allowed_ids))
        cursor.execute(
            f"SELECT id, nome, cnpj, sindico, telefone, email FROM predios WHERE id IN ({placeholders})",
            allowed_ids
        )
    else:
        conn.close()
        return jsonify([])

    predios = [
        dict(zip(['id', 'nome', 'cnpj', 'sindico', 'telefone', 'email'], row))
        for row in cursor.fetchall()
    ]
    conn.close()
    return jsonify(predios)

@bp_predios.route('/<int:predio_id>', methods=['DELETE'])
def remover_predio(predio_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Buscar nome do prédio para exibir na mensagem final
    cursor.execute("SELECT nome FROM predios WHERE id = ?", (predio_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Prédio não encontrado."}), 404
    nome_predio = row[0]

    # Verifica dependências
    tabelas_referenciando = []
    tabelas = {
        "apartamentos": "SELECT 1 FROM apartamentos WHERE predio_id = ? LIMIT 1",
        "contas_prediais": "SELECT 1 FROM contas_prediais WHERE predio_id = ? LIMIT 1",
        "metodos_prediais": "SELECT 1 FROM metodos_prediais WHERE predio_id = ? LIMIT 1",
    }

    for nome_tabela, query in tabelas.items():
        cursor.execute(query, (predio_id,))
        if cursor.fetchone():
            tabelas_referenciando.append(nome_tabela)

    if tabelas_referenciando:
        conn.close()
        tabelas_str = ", ".join(tabelas_referenciando)
        return jsonify({
            "status": "erro",
            "mensagem": f"Não é possível remover o prédio '{nome_predio}'. Ele está vinculado às tabelas: {tabelas_str}.",
            "referencias": tabelas_referenciando
        }), 400

    # Remove se não houver dependências
    cursor.execute("DELETE FROM predios WHERE id = ?", (predio_id,))
    conn.commit()
    conn.close()

    return jsonify({"status": "ok", "mensagem": f"Prédio '{nome_predio}' removido com sucesso."})


@bp_predios.route('/<int:predio_id>', methods=['PUT'])
def atualizar_predio(predio_id):
    data = request.get_json()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE predios SET nome = ?, cnpj = ?, sindico = ?, telefone = ?, email = ?
        WHERE id = ?
    """, (data['nome'], data['cnpj'], data['sindico'], data['telefone'], data.get('email'), predio_id))
    conn.commit()
    conn.close()
    return jsonify({"mensagem": "Prédio atualizado com sucesso."})
