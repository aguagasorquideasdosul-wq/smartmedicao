from flask import Blueprint, request, jsonify
import sqlite3
from config import DB_PATH

bp_metodos = Blueprint('bp_metodos', __name__, url_prefix='/api/metodos')

@bp_metodos.route('/listar', methods=['GET'])
def listar_metodos():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    predio_id = request.args.get("predio_id", type=int)

    query = """
        SELECT m.id, p.nome AS predio, m.tipo, m.metodo, m.parametros, m.data_inicio, m.data_fim
        FROM metodos_prediais m
        JOIN predios p ON m.predio_id = p.id
        WHERE 1=1
    """
    params = []
    if predio_id:
        query += " AND m.predio_id = ?"
        params.append(predio_id)

    query += " ORDER BY p.nome, m.tipo, m.data_inicio"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    resultado = [
        {
            "id": row[0],
            "predio": row[1],
            "tipo": row[2],
            "metodo": row[3],
            "parametros": row[4],
            "data_inicio": row[5],
            "data_fim": row[6]
        } for row in rows
    ]
    return jsonify(resultado)

@bp_metodos.route('/cadastrar', methods=['POST'])
def cadastrar_metodo():
    try:
        data = request.get_json()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Verificar sobreposição de datas
        cursor.execute("""
            SELECT 1
            FROM metodos_prediais
            WHERE predio_id = ? AND tipo = ? AND (
                (data_inicio <= ? AND (data_fim IS NULL OR data_fim >= ?))
                OR (? <= data_inicio AND (? >= data_fim OR data_fim IS NULL))
            )
        """, (
            data['predio_id'], data['tipo'],
            data['data_inicio'], data['data_inicio'],
            data['data_inicio'], data.get('data_fim')
        ))
        if cursor.fetchone():
            conn.close()
            return jsonify({
                "status": "erro",
                "mensagem": "Já existe um método cadastrado para este prédio e tipo com sobreposição de datas."
            }), 400

        # Inserir o novo método
        cursor.execute("""
            INSERT INTO metodos_prediais (predio_id, tipo, metodo, parametros, data_inicio, data_fim)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data['predio_id'], data['tipo'], data['metodo'], data.get('parametros'),
            data['data_inicio'], data.get('data_fim')
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Método cadastrado com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_metodos.route('/<int:id>', methods=['DELETE'])
def remover_metodo(id):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Verificar se o método está sendo usado
        cursor.execute("""
            SELECT 1
            FROM consumo_tarifas
            WHERE metodo = (SELECT metodo FROM metodos_prediais WHERE id = ?)
            LIMIT 1
        """, (id,))
        if cursor.fetchone():
            conn.close()
            return jsonify({
                "status": "erro",
                "mensagem": "Não é possível remover o método. Ele está sendo usado em cálculos."
            }), 400

        # Remover o método
        cursor.execute("DELETE FROM metodos_prediais WHERE id = ?", (id,))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Método removido com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_metodos.route('/<int:id>', methods=['PUT'])
def editar_metodo(id):
    try:
        data = request.get_json()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Verificar sobreposição de datas
        cursor.execute("""
            SELECT 1
            FROM metodos_prediais
            WHERE predio_id = ? AND tipo = ? AND id != ? AND (
                (data_inicio <= ? AND (data_fim IS NULL OR data_fim >= ?))
                OR (? <= data_inicio AND (? >= data_fim OR data_fim IS NULL))
            )
        """, (
            data['predio_id'], data['tipo'], id,
            data['data_inicio'], data['data_inicio'],
            data['data_inicio'], data.get('data_fim')
        ))
        if cursor.fetchone():
            conn.close()
            return jsonify({
                "status": "erro",
                "mensagem": "Já existe um método cadastrado para este prédio e tipo com sobreposição de datas. Edição cancelada."
            }), 400

        # Atualizar o método
        cursor.execute("""
            UPDATE metodos_prediais
            SET predio_id = ?, tipo = ?, metodo = ?, parametros = ?, data_inicio = ?, data_fim = ?
            WHERE id = ?
        """, (
            data['predio_id'], data['tipo'], data['metodo'], data.get('parametros'),
            data['data_inicio'], data.get('data_fim'), id
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Método atualizado com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500