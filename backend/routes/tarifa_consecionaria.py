from flask import Blueprint, request, jsonify
from datetime import datetime
import sqlite3
from config import DB_PATH

bp_tarifas = Blueprint('bp_tarifas', __name__, url_prefix='/api/tarifas')

@bp_tarifas.route('/listar', methods=['GET'])
def listar_tarifas():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT t.id, p.nome AS predio, t.tipo, t.faixa_inicio, t.faixa_fim, t.preco, t.acumulado, t.data_inicio, t.data_fim
        FROM tarifas t
        JOIN predios p ON t.predio_id = p.id
        ORDER BY p.nome, t.tipo, t.data_inicio
    """)
    rows = cursor.fetchall()
    conn.close()
    resultado = [
        {
            "id": row[0],
            "predio": row[1],
            "tipo": row[2],
            "faixa_inicio": row[3],
            "faixa_fim": row[4],
            "preco": row[5],
            "acumulado": row[6],
            "data_inicio": row[7],
            "data_fim": row[8]
        } for row in rows
    ]
    return jsonify(resultado)

def faixas_sobrepoem(f1_ini, f1_fim, f2_ini, f2_fim):
    """Verifica se duas faixas de consumo se sobrepõem."""
    return f1_ini < f2_fim and f2_ini < f1_fim


def datas_sobrepoem(d1_ini, d1_fim, d2_ini, d2_fim):
    """Verifica se dois períodos de vigência se sobrepõem."""
    if not d1_fim: d1_fim = datetime.max
    if not d2_fim: d2_fim = datetime.max
    return d1_ini <= d2_fim and d2_ini <= d1_fim

@bp_tarifas.route('/cadastrar', methods=['POST'])
def cadastrar_tarifa():
    try:
        data = request.get_json()
        predio_id = data['predio_id']
        tipo = data['tipo']
        faixa_inicio = float(data['faixa_inicio'])
        faixa_fim = float(data['faixa_fim'])
        preco = float(data['preco'])
        acumulado = float(data.get('acumulado', 0))
        data_inicio = datetime.strptime(data['data_inicio'], "%Y-%m-%d")
        data_fim = datetime.strptime(data['data_fim'], "%Y-%m-%d") if data.get('data_fim') else None

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Validar sobreposição de faixas e datas no banco
        cursor.execute("""
            SELECT faixa_inicio, faixa_fim, data_inicio, data_fim
            FROM tarifas
            WHERE predio_id = ? AND tipo = ?
        """, (predio_id, tipo))
        tarifas_existentes = cursor.fetchall()

        for faixa_ini_db, faixa_fim_db, data_ini_db, data_fim_db in tarifas_existentes:
            # Converter datas existentes para datetime
            data_ini_db = datetime.strptime(data_ini_db, "%Y-%m-%d")
            data_fim_db = datetime.strptime(data_fim_db, "%Y-%m-%d") if data_fim_db else None

            # Verificar se há sobreposição simultânea de faixas e datas
            faixas_conflitam = faixas_sobrepoem(faixa_inicio, faixa_fim, faixa_ini_db, faixa_fim_db)
            datas_conflitam = datas_sobrepoem(data_inicio, data_fim, data_ini_db, data_fim_db)

            if faixas_conflitam and datas_conflitam:
                conn.close()
                return jsonify({
                    "status": "erro",
                    "mensagem": "Já existe uma tarifa cadastrada com faixas e datas sobrepostas."
                }), 400

        # Inserir a nova tarifa
        cursor.execute("""
            INSERT INTO tarifas (predio_id, tipo, faixa_inicio, faixa_fim, preco, acumulado, data_inicio, data_fim)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            predio_id,
            tipo,
            faixa_inicio,
            faixa_fim,
            preco,
            acumulado,
            data['data_inicio'],
            data.get('data_fim')
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Tarifa cadastrada com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500
    
@bp_tarifas.route('/<int:id>', methods=['DELETE'])
def remover_tarifa(id):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Buscar informações da tarifa
        cursor.execute("SELECT tipo, data_inicio, data_fim FROM tarifas WHERE id = ?", (id,))
        tarifa = cursor.fetchone()
        if not tarifa:
            conn.close()
            return jsonify({"status": "erro", "mensagem": "Tarifa não encontrada."}), 404

        tipo, data_inicio, data_fim = tarifa

        # Verificar se a tarifa foi usada em cálculos de consumo
        cursor.execute("""
            SELECT 1
            FROM consumo_tarifas ct
            JOIN consumos c ON ct.consumo_id = c.id
            WHERE c.tipo = ? AND c.mes_ano BETWEEN ? AND ?
            LIMIT 1
        """, (tipo, data_inicio, data_fim or datetime.now().strftime("%Y-%m-%d")))
        if cursor.fetchone():
            conn.close()
            return jsonify({
                "status": "erro",
                "mensagem": "Não é possível remover a tarifa. Ela foi usada em cálculos de consumo."
            }), 400

        # Remover a tarifa
        cursor.execute("DELETE FROM tarifas WHERE id = ?", (id,))
        conn.commit()
        conn.close()

        return jsonify({"status": "ok", "mensagem": "Tarifa removida com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500
    

@bp_tarifas.route('/<int:id>', methods=['PUT'])
def editar_tarifa(id):
    try:
        data = request.get_json()
        predio_id = data['predio_id']
        tipo = data['tipo']
        faixa_inicio = float(data['faixa_inicio'])
        faixa_fim = float(data['faixa_fim'])
        preco = float(data['preco'])
        acumulado = float(data.get('acumulado', 0))
        data_inicio = datetime.strptime(data['data_inicio'], "%Y-%m-%d")
        data_fim = datetime.strptime(data['data_fim'], "%Y-%m-%d") if data.get('data_fim') else None

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Validar sobreposição de faixas e datas
        cursor.execute("""
            SELECT faixa_inicio, faixa_fim, data_inicio, data_fim
            FROM tarifas
            WHERE predio_id = ? AND tipo = ? AND id != ?
        """, (predio_id, tipo, id))
        tarifas_existentes = cursor.fetchall()

        for faixa_ini_db, faixa_fim_db, data_ini_db, data_fim_db in tarifas_existentes:
            data_ini_db = datetime.strptime(data_ini_db, "%Y-%m-%d")
            data_fim_db = datetime.strptime(data_fim_db, "%Y-%m-%d") if data_fim_db else None

            if faixas_sobrepoem(faixa_inicio, faixa_fim, faixa_ini_db, faixa_fim_db) and datas_sobrepoem(data_inicio, data_fim, data_ini_db, data_fim_db):
                conn.close()
                return jsonify({
                    "status": "erro",
                    "mensagem": "Já existe uma tarifa cadastrada com faixas e datas sobrepostas."
                }), 400

        # Atualizar a tarifa
        cursor.execute("""
            UPDATE tarifas
            SET predio_id = ?, tipo = ?, faixa_inicio = ?, faixa_fim = ?, preco = ?, acumulado = ?, data_inicio = ?, data_fim = ?
            WHERE id = ?
        """, (
            predio_id, tipo, faixa_inicio, faixa_fim, preco, acumulado, data['data_inicio'], data.get('data_fim'), id
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Tarifa atualizada com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500