
from flask import Blueprint, request, jsonify
import sqlite3
import traceback
import os
import sys
from config import DB_PATH

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'importers')))
from backend.scripts.importers.import_apartamentos import verificar_apartamento_existente, inserir_apartamento_dados

bp_apartamentos = Blueprint('bp_apartamentos', __name__, url_prefix='/api/apartamentos')


@bp_apartamentos.route('/listar', methods=['GET'])
def listar_apartamentos():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    predio_id = request.args.get("predio_id", type=int)
    nome_apto = request.args.get("nome", "").strip().lower()
    proprietario = request.args.get("prop", "").strip().lower()

    query = """
        SELECT a.id, a.nome_apto, a.proprietario, a.telefone, a.email, p.nome as nome_predio
        FROM apartamentos a
        JOIN predios p ON p.id = a.predio_id
        WHERE 1=1
    """
    params = []

    if predio_id:
        query += " AND a.predio_id = ?"
        params.append(predio_id)

    if nome_apto:
        query += " AND LOWER(a.nome_apto) LIKE ?"
        params.append(f"%{nome_apto}%")

    if proprietario:
        query += " AND LOWER(a.proprietario) LIKE ?"
        params.append(f"%{proprietario}%")

    query += " ORDER BY p.nome, a.nome_apto"

    cursor.execute(query, params)
    resultado = [
        {
            "id": row[0],
            "nome_apto": row[1],
            "proprietario": row[2],
            "telefone": row[3],
            "email": row[4],
            "predio": row[5]
        }
        for row in cursor.fetchall()
    ]

    conn.close()
    return jsonify(resultado)

@bp_apartamentos.route('/cadastrar', methods=['POST'])
def cadastrar_apartamento():
    try:
        data = request.get_json()

        if not data:
            return jsonify({"status": "erro", "mensagem": "Dados JSON não recebidos"}), 400

        force = data.pop("force", False)

        predio_id = data.get("predio_id")
        nome_apto = data.get("nome_apto", "").strip()
        proprietario = data.get("proprietario", "").strip()
        email = data.get("email", "").strip()
        telefone = data.get("telefone", "").strip()

        if not predio_id or not nome_apto:
            return jsonify({
                "status": "erro",
                "mensagem": "Campos obrigatórios ausentes: prédio e nome do apartamento."
            }), 400
        
        # Verificar se o apartamento já existe     
        existente = verificar_apartamento_existente(nome_apto, predio_id)

        if existente and not force:
            return jsonify({
                "status": "duplicado",
                "mensagem": f"Já existe um apartamento com o nome '{nome_apto}' neste prédio.",
                "dados_existentes": existente
            }), 409

        mensagem = inserir_apartamento_dados(data, force=force)
        return jsonify({"status": "ok", "mensagem": mensagem}), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "erro","mensagem": f"Erro ao cadastrar apartamento: {str(e)}"}), 500


@bp_apartamentos.route('/<int:id>', methods=['PUT'])
def editar_apartamento(id):
    data = request.get_json()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE apartamentos
        SET nome_apto = ?, proprietario = ?, telefone = ?, email = ?, predio_id = ?
        WHERE id = ?
    """, (
        data['nome_apto'],
        data['proprietario'],
        data['telefone'],
        data['email'],
        data['predio_id'],
        id
    ))

    conn.commit()
    conn.close()
    return jsonify({"mensagem": "Apartamento atualizado com sucesso."})


@bp_apartamentos.route('/<int:id>', methods=['DELETE'])
def deletar_apartamento(id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    print("procurando apto id " ,id)
    # Buscar nome do apartamento
    cursor.execute("SELECT nome_apto FROM apartamentos WHERE id = ?", (id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Apartamento não encontrado."}), 404
    nome_apto = row[0]

    # Verificar se está sendo referenciado
    tabelas_referenciando = []
    tabelas = {
        "medidores": "SELECT 1 FROM medidores WHERE apto_id = ? LIMIT 1",
        "leituras": "SELECT 1 FROM leituras WHERE apto_id = ? LIMIT 1",
        "consumos": "SELECT 1 FROM consumos WHERE apto_id = ? LIMIT 1"
    }

    for nome_tabela, query in tabelas.items():
        cursor.execute(query, (id,))
        if cursor.fetchone():
            tabelas_referenciando.append(nome_tabela)

    if tabelas_referenciando:
        conn.close()
        tabelas_str = ", ".join(tabelas_referenciando)
        return jsonify({
            "status": "erro",
            "mensagem": f"Não é possível remover o apartamento '{nome_apto}'. Ele está vinculado às tabelas: {tabelas_str}.",
            "referencias": tabelas_referenciando
        }), 400

    # Se não há dependência, remove
    cursor.execute("DELETE FROM apartamentos WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return jsonify({"status": "ok", "mensagem": f"Apartamento '{nome_apto}' removido com sucesso."})
