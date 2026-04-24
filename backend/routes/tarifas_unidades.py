from flask import Blueprint, request, jsonify, session
import sqlite3
from config import DB_PATH
from scripts.compute.calcular_tarifas import calcular_tarifas
import json

bp_tarifas_unidades = Blueprint('bp_tarifas_unidades', __name__, url_prefix='/api/tarifas_unidades')

@bp_tarifas_unidades.route('/calcular', methods=['POST'])
def calcular_tarifas_api():
    try:
        # Obter os dados da requisição
        data = request.get_json()
        predio_id = data.get('predio_id')
        mes_ano = data.get('mes_ano')
        tipo = data.get('tipo')
        force = data.get('force', False)

        if not predio_id or not mes_ano or not tipo:
            return jsonify({"status": "erro", "mensagem": "Parâmetros obrigatórios ausentes: predio_id, mes_ano ou tipo."}), 400

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Verificar se já existem tarifas calculadas para o período, tipo e prédio
        cursor.execute("""
            SELECT COUNT(*)
            FROM consumo_tarifas ct
            JOIN consumos c ON c.id = ct.consumo_id
            JOIN apartamentos a ON a.id = c.apto_id
            WHERE c.mes_ano = ? AND c.tipo = ? AND a.predio_id = ?
        """, (mes_ano, tipo, predio_id))
        tarifas_existentes = cursor.fetchone()[0]


        if tarifas_existentes > 0 and not force:
            conn.close()
            return jsonify({
                "status": "existe",
                "mensagem": f"Já existem tarifas calculadas para o período {mes_ano}, tipo {tipo}. Use force=True para sobrescrever."
            }), 400

        # Verificar se existem consumos necessários para o cálculo
        cursor.execute("""
            SELECT COUNT(*)
            FROM consumos c
            JOIN apartamentos a ON a.id = c.apto_id
            WHERE c.mes_ano = ? AND c.tipo = ? AND a.predio_id = ?
        """, (mes_ano, tipo, predio_id))
        consumos_existentes = cursor.fetchone()[0]

        if consumos_existentes == 0:
            conn.close()
            return jsonify({
                "status": "erro",
                "mensagem": f"Não existem consumos calculados para o período {mes_ano}, tipo {tipo}. Calcule os consumos antes de continuar."
            }), 400

        # Buscar o nome do prédio
        cursor.execute("SELECT nome FROM predios WHERE id = ?", (predio_id,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return jsonify({"status": "erro", "mensagem": "Prédio não encontrado."}), 404

        nome_predio = row[0]

        # Chamar o método de cálculo de tarifas
        result = calcular_tarifas(mes_ano, nome_predio, tipo)

        if result.get("status") == "erro":
            return jsonify(result), 500 
        else:
            return jsonify(result), 200        

    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500
    

@bp_tarifas_unidades.route('/listar', methods=['GET'])
def listar_tarifas():
    try:
        if 'user_id' not in session:
            return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Obter os filtros da requisição
        predio_id = request.args.get("predio_id", type=int)
        nome_apto = request.args.get("nome_apto", "").strip().lower()
        mes_ano = request.args.get("mes_ano", "").strip()
        tipo = request.args.get("tipo", "").strip().lower()

        # Construir a consulta SQL
        query = """
            SELECT ct.id, p.nome AS predio, a.nome_apto AS apartamento, c.tipo, c.mes_ano, 
                   ct.valor, ct.desconto, ct.detalhe_json
            FROM consumo_tarifas ct
            JOIN consumos c ON c.id = ct.consumo_id
            JOIN apartamentos a ON a.id = c.apto_id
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
            query += " AND LOWER(a.nome_apto) LIKE ?"
            params.append(f"%{nome_apto}%")
        if mes_ano:
            query += " AND c.mes_ano = ?"
            params.append(mes_ano)
        if tipo:
            query += " AND LOWER(c.tipo) = ?"
            params.append(tipo)

        query += " ORDER BY p.nome, a.nome_apto, c.mes_ano"

        # Executar a consulta
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        # Processar os resultados
        resultado = [
            {
                "id": row[0],
                "predio": row[1],
                "apartamento": row[2],
                "tipo": row[3],
                "mes_ano": row[4],
                "valor": row[5],
                "desconto": row[6],
                "detalhes": json.loads(row[7]) if row[7] else None  # Converter JSON para dicionário
            } for row in rows
        ]
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500