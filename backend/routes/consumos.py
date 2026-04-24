from flask import Blueprint, request, jsonify, session
import sqlite3
from config import DB_PATH

from scripts.compute.calcular_consumos import calcular_consumos

bp_consumos = Blueprint('bp_consumos', __name__, url_prefix='/api/consumos')

@bp_consumos.route('/listar', methods=['GET'])
def listar_consumos():
    try:
        if 'user_id' not in session:
            return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        predio_id = request.args.get("predio_id", type=int)
        nome_apto = request.args.get("nome_apto", "").strip().lower()
        mes_ano = request.args.get("mes_ano", "").strip()
        tipo = request.args.get("tipo", "").strip().lower()

        query = """
            SELECT c.id, p.nome AS predio, a.nome_apto AS apartamento, c.tipo, c.mes_ano, 
            c.leitura_anterior, c.leitura_atual, c.consumo, c.observacao
            FROM consumos c
            JOIN apartamentos a ON c.apto_id = a.id
            JOIN predios p ON a.predio_id = p.id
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
            query += f" AND p.id IN ({placeholders})"
            params.extend(allowed)
        elif session.get('role') == 'morador':
            query += " AND LOWER(a.email) = ?"
            params.append(session.get('user_email'))
        elif predio_id:
            query += " AND p.id = ?"
            params.append(predio_id)
        if nome_apto:
            query += " AND UPPER(a.nome_apto) LIKE ?"
            params.append(f"%{nome_apto}%")
        if mes_ano:
            query += " AND c.mes_ano = ?"
            params.append(mes_ano)
        if tipo:
            query += " AND LOWER(c.tipo) = ?"
            params.append(tipo)

        query += " ORDER BY p.nome, a.nome_apto, c.mes_ano"

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        resultado = [
            {
                "id": row[0],
                "predio": row[1],
                "apartamento": row[2],
                "tipo": row[3],
                "mes_ano": row[4],
                "leitura_anterior": row[5],
                "leitura_atual": row[6],
                "consumo": row[7],
                "observacao": row[8] 
            } for row in rows
        ]
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_consumos.route('/calcular', methods=['POST'])
def calcular_consumos_api():
    try:
        # Obter os dados da requisição
        data = request.get_json()
        predio_id = data['predio_id'] 
        tipo = data['tipo']
        mes_ano = data['mes_ano']
        force = data.get('force', False)  # Por padrão, force é False

        # Buscar o nome do prédio com base no predio_id
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT nome FROM predios WHERE id = ?", (predio_id,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return jsonify({"status": "erro", "mensagem": "Prédio não encontrado."}), 404

        nome_predio = row[0]  # Nome do prédio
        print("NOME PREDIO: ", nome_predio)
        print("tipo: ", tipo)
        print("mes_ano: ", mes_ano)

        # Chamar a função de cálculo reutilizável
        resultado = calcular_consumos(mes_ano, nome_predio, tipo_especifico=tipo, override=force)

        print("RESULTADO: ", resultado)
        if not resultado:
            return jsonify({"status": "erro", "mensagem": "Erro detectado durante o calculo de consumos para o prédio e tipo especificados."}), 404
        elif resultado.get("status") == "existe": 
            return jsonify(resultado), 400
        elif resultado.get("status") == "ok":
             return jsonify(resultado)
        
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500
    
    return jsonify({"status": "ok", "mensagem": "Leitura cadastrada com sucesso."})