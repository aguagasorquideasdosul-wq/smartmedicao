from flask import Blueprint, request, jsonify, session
import sqlite3
import os
import sys
import traceback
from config import DB_PATH

from werkzeug.utils import secure_filename
from backend.scripts.importers.import_medidores import import_dados


# Importar funções de inserção e verificação de medidores
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'importers')))
from backend.scripts.importers.import_medidores import inserir_medidor_dados, verificar_medidor_existente

bp_medidores = Blueprint('bp_medidores', __name__, url_prefix='/api/medidores')

@bp_medidores.route('/importar', methods=['POST'])
def importar_medidores():
    try:
        # Verificar se o arquivo foi enviado
        if 'file' not in request.files:
            return jsonify({"status": "erro", "mensagem": "Nenhum arquivo enviado."}), 400

        file = request.files['file']

        # Verificar se o arquivo é um CSV
        if not file.filename.endswith('.csv'):
            return jsonify({"status": "erro", "mensagem": "O arquivo deve estar no formato CSV."}), 400

        # Salvar o arquivo temporariamente
        filename = secure_filename(file.filename)
        temp_path = os.path.join("temp", filename)
        os.makedirs("temp", exist_ok=True)
        file.save(temp_path)

        # Importar os dados do CSV
        result = import_dados(temp_path)

        # Remover o arquivo temporário
        os.remove(temp_path)

        if result.get("status") == "erro":
            return jsonify(result), 400 
        else:
            return jsonify(result), 200 

    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_medidores.route('/listar', methods=['GET'])
def listar_medidores():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    predio_id = request.args.get("predio_id", type=int)
    nome_apto = request.args.get("nome_apto", "").strip().lower()
    tipo = request.args.get("tipo", "").strip().lower()

    query = """
        SELECT m.id, m.tipo, m.data_instalacao, m.data_remocao,
               m.leitura_inicial, m.leitura_final,
               a.id AS apto_id, a.nome_apto, p.nome
        FROM medidores m
        JOIN apartamentos a ON a.id = m.apto_id
        JOIN predios p ON p.id = a.predio_id
        WHERE 1=1
    """
    params = []
    if session.get('role') == 'admin_predio':
        cursor.execute("SELECT id FROM predios WHERE LOWER(email) = ?", (session.get('user_email'),))
        allowed = [row[0] for row in cursor.fetchall()]
        if not allowed:
            conn.close()
            return jsonify([])
        placeholders = ','.join(['?'] * len(allowed))
        query += f" AND a.predio_id IN ({placeholders})"
        params.extend(allowed)
    elif session.get('role') == 'morador':
        query += " AND LOWER(a.email) = ?"
        params.append(session.get('user_email'))
    elif predio_id:
        query += " AND a.predio_id = ?"
        params.append(predio_id)
    if nome_apto:
        query += " AND LOWER(a.nome_apto) LIKE ?"
        params.append(f"%{nome_apto}%")       
    if tipo:
        query += " AND LOWER(m.tipo) = ?"
        params.append(tipo)

    query += " ORDER BY p.nome, a.nome_apto, m.tipo"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    resultado = [
        {
            "id": row[0],
            "tipo": row[1],
            "data_instalacao": row[2],
            "data_remocao": row[3],
            "leitura_inicial": row[4],
            "leitura_final": row[5],
            "apto_id": row[6],  # Incluído o apto_id
            "nome_apto": row[7],
            "predio": row[8]
        } for row in rows
    ]
    return jsonify(resultado)

@bp_medidores.route('/cadastrar', methods=['POST'])
def cadastrar_medidor():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"status": "erro", "mensagem": "Dados JSON não recebidos."}), 400

        #force = data.pop("force", False)

        resultado = inserir_medidor_dados(data)
        if isinstance(resultado, dict) and resultado.get("status") == "erro":
            return jsonify(resultado), 400

        return jsonify({"status": "ok", "mensagem": resultado}), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "erro", "mensagem": f"Erro ao cadastrar medidor: {str(e)}"}), 500


@bp_medidores.route('/<int:id>', methods=['PUT'])
def editar_medidor(id):
    if session.get('role') != 'admin':
        return jsonify({"status": "erro", "mensagem": "Acesso negado."}), 403
    try:
        data = request.get_json()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE medidores
            SET apto_id = ?, tipo = ?, data_instalacao = ?, data_remocao = ?,
                leitura_inicial = ?, leitura_final = ?
            WHERE id = ?
        """, (
            data['apto_id'],
            data['tipo'],
            data['data_instalacao'],
            data.get('data_remocao'),
            data['leitura_inicial'],
            data.get('leitura_final'),
            id
        ))

        conn.commit()
        conn.close()
        return jsonify({"mensagem": "Medidor atualizado com sucesso."})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_medidores.route('/<int:id>', methods=['DELETE'])
def remover_medidor(id):
    if session.get('role') != 'admin':
        return jsonify({"status": "erro", "mensagem": "Acesso negado."}), 403

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Buscar informações do medidor
    cursor.execute("SELECT id, tipo FROM medidores WHERE id = ?", (id,))
    medidor = cursor.fetchone()
    if not medidor:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Medidor não encontrado."}), 404

    # Verificar se o medidor está sendo referenciado na tabela leituras
    cursor.execute("SELECT 1 FROM leituras WHERE medidor_id = ? LIMIT 1", (id,))
    if cursor.fetchone():
        conn.close()
        return jsonify({
            "status": "erro",
            "mensagem": "Não é possível remover o medidor. Ele está vinculado à tabela de leituras."
        }), 400

    # Se não há dependências, remove o medidor
    cursor.execute("DELETE FROM medidores WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return jsonify({"status": "ok", "mensagem": f"Medidor do tipo '{medidor[1]}' removido com sucesso."})