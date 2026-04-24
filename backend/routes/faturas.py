from flask import Blueprint, request, jsonify, session
import sqlite3
from config import DB_PATH

bp_faturas = Blueprint('bp_faturas', __name__, url_prefix='/api/faturas')

@bp_faturas.route('/listar', methods=['GET'])
def listar_faturas():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    predio_id = request.args.get("predio_id", type=int)
    tipo = request.args.get("tipo", "").strip().lower()

    query = """
        SELECT f.id, p.nome AS predio, f.tipo, f.mes_ano, f.valor_total,
               f.leitura_anterior, f.leitura_atual, f.volume_faturado,
               f.volume_residual, f.observacao
        FROM contas_prediais f
        JOIN predios p ON f.predio_id = p.id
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
        query += f" AND f.predio_id IN ({placeholders})"
        params.extend(allowed)
    elif session.get('role') == 'morador':
        query += " AND f.predio_id IN (SELECT predio_id FROM apartamentos WHERE LOWER(email) = ?)"
        params.append(session.get('user_email'))
    elif predio_id:
        query += " AND f.predio_id = ?"
        params.append(predio_id)
    if tipo:
        query += " AND LOWER(f.tipo) = ?"
        params.append(tipo)

    query += " ORDER BY p.nome, f.mes_ano"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    resultado = [
        {
            "id": row[0],
            "predio": row[1],
            "tipo": row[2],
            "mes_ano": row[3],
            "valor_total": row[4],
            "leitura_anterior": row[5],
            "leitura_atual": row[6],
            "volume_faturado": row[7],
            "volume_residual": row[8],
            "observacao": row[9]
        } for row in rows
    ]
    return jsonify(resultado)

@bp_faturas.route('/cadastrar', methods=['POST'])
def cadastrar_fatura():
    try:
        data = request.get_json()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Verificar se já existe uma fatura para o mesmo prédio, tipo e mês/ano
        cursor.execute("""
            SELECT id, mes_ano, valor_total
            FROM contas_prediais
            WHERE predio_id = ? AND tipo = ? AND mes_ano = ?
        """, (data['predio_id'], data['tipo'], data['mes_ano']))
        fatura_existente = cursor.fetchone()

        if fatura_existente:
            return jsonify({
                "status": "alerta",
                "mensagem": "Já existe uma fatura cadastrada para este prédio, tipo e mês/ano.",
                "fatura_existente": {
                    "id": fatura_existente[0],
                    "mes_ano": fatura_existente[1],
                    "valor_total": fatura_existente[2]
                }
            }), 409

        # Inserir a nova fatura
        cursor.execute("""
            INSERT INTO contas_prediais (predio_id, tipo, mes_ano, valor_total,
                                         leitura_anterior, leitura_atual,
                                         volume_faturado, volume_residual, observacao)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['predio_id'], data['tipo'], data['mes_ano'], data['valor_total'],
            data.get('leitura_anterior'), data.get('leitura_atual'),
            data.get('volume_faturado'), data.get('volume_residual'),
            data.get('observacao')
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Fatura cadastrada com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500


@bp_faturas.route('/<int:id>', methods=['DELETE'])
def remover_fatura(id):
    if session.get('role') != 'admin':
        return jsonify({"status": "erro", "mensagem": "Acesso negado."}), 403
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Buscar informações da fatura
        cursor.execute("SELECT tipo, mes_ano FROM contas_prediais WHERE id = ?", (id,))
        fatura = cursor.fetchone()
        if not fatura:
            conn.close()
            return jsonify({"status": "erro", "mensagem": "Fatura não encontrada."}), 404

        tipo, mes_ano = fatura

        # Verificar se a fatura foi usada em cálculos de consumo ou tarifas
        cursor.execute("""
            SELECT 1
            FROM consumo_tarifas ct
            JOIN consumos c ON ct.consumo_id = c.id
            WHERE c.tipo = ? AND c.mes_ano = ?
            LIMIT 1
        """, (tipo, mes_ano))
        if cursor.fetchone():
            conn.close()
            return jsonify({
                "status": "alerta",
                "mensagem": "A fatura está vinculada a cálculos de consumo e tarifas. Deseja realmente removê-la?"
            }), 400

        # Remover a fatura
        cursor.execute("DELETE FROM contas_prediais WHERE id = ?", (id,))
        conn.commit()
        conn.close()

        return jsonify({"status": "ok", "mensagem": "Fatura removida com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

    
@bp_faturas.route('/<int:id>', methods=['PUT'])
def editar_fatura(id):
    if session.get('role') != 'admin':
        return jsonify({"status": "erro", "mensagem": "Acesso negado."}), 403
    try:
        data = request.get_json()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Atualizar a fatura
        cursor.execute("""
            UPDATE contas_prediais
            SET predio_id = ?, tipo = ?, mes_ano = ?, valor_total = ?,
                leitura_anterior = ?, leitura_atual = ?, volume_faturado = ?,
                volume_residual = ?, observacao = ?
            WHERE id = ?
        """, (
            data['predio_id'], data['tipo'], data['mes_ano'], data['valor_total'],
            data.get('leitura_anterior'), data.get('leitura_atual'),
            data.get('volume_faturado'), data.get('volume_residual'),
            data.get('observacao'), id
        ))
        conn.commit()
        conn.close()

        return jsonify({"status": "ok", "mensagem": "Fatura atualizada com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500 