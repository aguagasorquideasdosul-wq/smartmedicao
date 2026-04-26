from flask import Blueprint, request, jsonify

import os
from werkzeug.utils import secure_filename
from backend.scripts.importers.import_leituras import import_dados
from backend.scripts.r2_storage import upload_to_r2

from backend.db import get_connection


bp_leituras = Blueprint('bp_leituras', __name__, url_prefix='/api/leituras')



@bp_leituras.route('/importar', methods=['POST'])
def importar_leituras():
    try:
        # Verificar se o arquivo foi enviado
        if 'file' not in request.files:
            return jsonify({"status": "erro", "mensagem": "Nenhum arquivo enviado."}), 400

        file = request.files['file']

        # Verificar se o arquivo é um CSV ou JSON
        if not (file.filename.endswith('.csv') or file.filename.endswith('.json')):
            return jsonify({"status": "erro", "mensagem": "O arquivo deve estar no formato CSV ou JSON."}), 400

        # Capturar o parâmetro force
        force = request.args.get('force', 'false').lower() == 'true'
        
        # Salvar o arquivo temporariamente
        filename = secure_filename(file.filename)
        temp_path = os.path.join("temp", filename)
        os.makedirs("temp", exist_ok=True)
        file.save(temp_path)

        # Importar os dados do CSV
        resultados = import_dados(temp_path)

        # Remover o arquivo temporário
        os.remove(temp_path)

        if resultados.get("status") == "alerta":
            # Se houver problemas, retornar o resumo
            return jsonify(resultados), 400

        return jsonify(resultados), 200
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_leituras.route('/listar', methods=['GET'])
def listar_leituras():
    conn = get_connection()
    cursor = conn.cursor()

    predio_id = request.args.get("predio_id", type=int)
    tipo = request.args.get("tipo", "").strip().lower()
    mes = request.args.get("mes", "").strip()
    nome_apto = request.args.get("nome_apto", "").strip().lower()

    query = """
        SELECT l.id, p.nome AS predio, a.id AS apto_id, a.nome_apto AS apartamento, l.tipo, l.mes_ano,
               l.data_leitura, l.valor
        FROM leituras l
        JOIN apartamentos a ON l.apto_id = a.id
        JOIN predios p ON a.predio_id = p.id
        WHERE 1=1
    """
    params = []
    if predio_id:
        query += " AND p.id = ?"
        params.append(predio_id)
    if tipo:
        query += " AND LOWER(l.tipo) = ?"
        params.append(tipo)
    if mes:
        query += " AND l.mes_ano = ?"
        params.append(mes)
    if nome_apto:
        query += " AND LOWER(a.nome_apto) LIKE ?"
        params.append(f"%{nome_apto}%")

    query += " ORDER BY p.nome, a.nome_apto, l.mes_ano"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    resultado = [
        {
            "id": row[0],
            "predio": row[1],
            "apto_id": row[2],
            "apartamento": row[3],
            "tipo": row[4],
            "mes_ano": row[5],
            "data_leitura": row[6],
            "valor": row[7]
        } for row in rows
    ]
    return jsonify(resultado)

@bp_leituras.route('/upload-imagem/<int:leitura_id>', methods=['POST'])
def upload_imagem_leitura(leitura_id):
    """Upload de imagem para uma leitura específica"""
    try:
        # Verificar se a leitura existe e obter dados
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT l.id, l.tipo, l.mes_ano, l.data_leitura, a.nome_apto, p.id as predio_id
            FROM leituras l
            JOIN apartamentos a ON l.apto_id = a.id
            JOIN predios p ON a.predio_id = p.id
            WHERE l.id = ?
        """, (leitura_id,))

        leitura = cursor.fetchone()
        if not leitura:
            conn.close()
            return jsonify({"status": "erro", "mensagem": "Leitura não encontrada"}), 404

        leitura_data = {
            'id': leitura[0],
            'tipo': leitura[1],
            'mes_ano': leitura[2],
            'data_leitura': leitura[3],
            'apto': leitura[4],
            'predio_id': leitura[5]
        }

        # Verificar se arquivo foi enviado
        if 'imagem' not in request.files:
            conn.close()
            return jsonify({"status": "erro", "mensagem": "Nenhuma imagem enviada"}), 400

        file = request.files['imagem']
        if file.filename == '':
            conn.close()
            return jsonify({"status": "erro", "mensagem": "Nome de arquivo vazio"}), 400

        # Validar tipo de arquivo
        if not file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            conn.close()
            return jsonify({"status": "erro", "mensagem": "Apenas arquivos PNG e JPG são permitidos"}), 400

        # Preparar estrutura de pastas e nome do arquivo
        tipo_capitalizado = leitura_data['tipo'].capitalize()
        ano, mes = leitura_data['mes_ano'].split('-')
        pasta_mes = f"{mes}-{ano}"

        # Nome do arquivo mantendo a convenção atual
        nome_arquivo = f"{tipo_capitalizado}-{leitura_data['apto']}-{leitura_data['data_leitura'].strftime('%d-%m-%Y')}.jpg"

        # Caminho do objeto no R2
        object_key = f"predio-{leitura_data['predio_id']:03d}/{leitura_data['tipo']}/{pasta_mes}/{nome_arquivo}"

        # Salvar temporariamente
        temp_path = os.path.join("temp", secure_filename(file.filename))
        os.makedirs("temp", exist_ok=True)
        file.save(temp_path)

        # Upload para R2
        try:
            url = upload_to_r2(temp_path, object_key)
        except Exception as e:
            os.remove(temp_path)
            conn.close()
            return jsonify({"status": "erro", "mensagem": f"Erro no upload: {str(e)}"}), 500

        # Salvar no banco
        cursor.execute("""
            INSERT INTO leitura_imagens (leitura_id, url, tipo)
            VALUES (?, ?, ?)
            ON CONFLICT (leitura_id) DO UPDATE SET
                url = EXCLUDED.url,
                tipo = EXCLUDED.tipo,
                criado_em = CURRENT_TIMESTAMP
        """, (leitura_id, url, leitura_data['tipo']))

        conn.commit()
        conn.close()

        # Limpar arquivo temporário
        os.remove(temp_path)

        return jsonify({
            "status": "ok",
            "mensagem": "Imagem enviada com sucesso",
            "url": url,
            "object_key": object_key
        }), 200

    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_leituras.route('/cadastrar', methods=['POST'])
def cadastrar_leitura():
    try:
        data = request.get_json()
        conn = get_connection()
        cursor = conn.cursor()

        # Calcular o campo mes_ano a partir da data_leitura
        data_leitura = data['data_leitura']
        mes_ano = '-'.join(data_leitura.split('-')[:2])  # Extrai "YYYY-MM" da data

        # Buscar o medidor ativo para o apartamento e tipo na data da leitura
        cursor.execute("""
            SELECT id FROM medidores
            WHERE apto_id = ? AND tipo = ? AND data_instalacao <= ?
            AND (data_remocao IS NULL OR data_remocao >= ?)
            ORDER BY data_instalacao DESC LIMIT 1
        """, (data['apto_id'], data['tipo'], data_leitura, data_leitura))
        medidor = cursor.fetchone()

        if not medidor:
            return jsonify({"status": "erro", "mensagem": "Medidor ativo não encontrado para o apartamento e tipo na data especificada."}), 400

        medidor_id = medidor[0]

        # Inserir a leitura
        cursor.execute("""
            INSERT INTO leituras (medidor_id, apto_id, tipo, data_leitura, mes_ano, valor)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            medidor_id, data['apto_id'], data['tipo'],
            data_leitura, mes_ano, data['valor']
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Leitura cadastrada com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@bp_leituras.route('/<int:id>', methods=['PUT'])
def editar_leitura(id):
    try:
        data = request.get_json()
        conn = get_connection()
        cursor = conn.cursor()

        # Buscar o medidor ativo para o apartamento e tipo na data da leitura
        cursor.execute("""
            SELECT id FROM medidores
            WHERE apto_id = ? AND tipo = ? AND data_instalacao <= ?
            AND (data_remocao IS NULL OR data_remocao >= ?)
            ORDER BY data_instalacao DESC LIMIT 1
        """, (data['apto_id'], data['tipo'], data['data_leitura'], data['data_leitura']))
        medidor = cursor.fetchone()

        if not medidor:
            return jsonify({"status": "erro", "mensagem": "Medidor ativo não encontrado para o apartamento e tipo na data especificada."}), 400

        medidor_id = medidor[0]

        # Atualizar a leitura
        cursor.execute("""
            UPDATE leituras
            SET medidor_id = ?, apto_id = ?, tipo = ?, data_leitura = ?, mes_ano = ?, valor = ?
            WHERE id = ?
        """, (
            medidor_id, data['apto_id'], data['tipo'],
            data['data_leitura'], data['mes_ano'], data['valor'], id
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Leitura atualizada com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500
@bp_leituras.route('/<int:id>', methods=['DELETE'])
def remover_leitura(id):
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Verificar se a leitura existe
        cursor.execute("SELECT id FROM leituras WHERE id = ?", (id,))
        if not cursor.fetchone():
            conn.close()
            return jsonify({"status": "erro", "mensagem": "Leitura não encontrada."}), 404

        # Remover a leitura
        cursor.execute("DELETE FROM leituras WHERE id = ?", (id,))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok", "mensagem": "Leitura removida com sucesso."})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500