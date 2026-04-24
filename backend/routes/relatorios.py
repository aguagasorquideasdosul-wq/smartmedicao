from flask import Blueprint, Response, request, jsonify, send_file, session
import sqlite3
import os
import zipfile
import io
from config import DB_PATH
from scripts.compute import relatorios as relatorios_compute  # Ajuste o caminho conforme necessário
import time

# Criação do Blueprint
bp_relatorios = Blueprint('bp_relatorios', __name__, url_prefix='/api/relatorios')

progress = 0

@bp_relatorios.route('/visualizar_global', methods=['GET'])
def visualizar_relatorio_global():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    predio_id = request.args.get('predio_id')

    # Verificar acesso ao prédio
    allowed_predios = session.get('predio_ids', [])
    if session.get('role') != 'admin' and int(predio_id) not in allowed_predios:
        return jsonify({"status": "erro", "mensagem": "Acesso negado ao prédio."}), 403

    mes = request.args.get('mes_ano')
    tipo = request.args.get('tipo')

    if not predio_id or not mes or not tipo:
        return jsonify({"status": "erro", "mensagem": "Parâmetros predio_id, mes_ano e tipo são obrigatórios."}), 400

    try:
        # Para moradores, filtrar apenas seus apartamentos
        apto_ids = None
        if session.get('role') == 'morador':
            apto_ids = session.get('apto_ids', [])
        
        dados = relatorios_compute.coletar_dados_relatorio_global(mes, predio_id, tipo, apto_ids)
        return jsonify({"status": "ok", **dados})
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500
    
def callback(value):
    """Função de callback para o progresso do download."""
    global progress
    print(f"Progresso: {value}%")
    progress = int(value)

@bp_relatorios.route('/progresso', methods=['GET'])
def obter_progresso():
    """Rota para retornar o progresso atual."""
    return jsonify({"progresso": progress})

@bp_relatorios.route('/gerar', methods=['POST'])
def gerar_relatorio_predial():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    try:
        #Obter os dados da requisição
        data = request.get_json()
        tipo_relatorio = data.get('tipo_relatorio')
        predio_id = data.get('predio_id')

        # Verificar acesso ao prédio
        allowed_predios = session.get('predio_ids', [])
        if session.get('role') != 'admin' and int(predio_id) not in allowed_predios:
            return jsonify({"status": "erro", "mensagem": "Acesso negado ao prédio."}), 403

        # Verificar se o usuário pode gerar XLS (apenas admin e admin_predio)
        if tipo_relatorio == "global" and session.get('role') == 'morador':
            return jsonify({"status": "erro", "mensagem": "Moradores não podem gerar relatórios XLS. Use a visualização em tela."}), 403

        mes_ano = data.get('mes_ano')
        tipo = data.get('tipo')
        apto = data.get('apto')

        global progress
        progress = 0

        arquivos_gerados, nomes_relatorios = [], []
        # Gerar os relatórios
        if(tipo_relatorio == "unidades"):
            arquivos_gerados, nomes_relatorios = relatorios_compute.gerar_relatorio_unidade(mes_ano, predio_id, tipo, apto, callback)
        else:
            xls_buffer = relatorios_compute.gerar_relatorio_global(mes_ano, predio_id, tipo)

            # Enviar o arquivo XLS como resposta
            return send_file(
                xls_buffer,
                as_attachment=True,
                download_name=f"relatorio_global_{tipo}_{mes_ano}.xlsx",
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )

        if not arquivos_gerados or len(arquivos_gerados) == 0:
            return jsonify({"status": "erro", "mensagem": "Nenhum relatório foi gerado."}), 400

        print("Arquivos gerados:", nomes_relatorios)
        # Se for apenas um arquivo, enviar diretamente
        if len(arquivos_gerados) == 1:
            return send_file(arquivos_gerados[0], as_attachment=True, download_name=nomes_relatorios[0], mimetype='application/pdf')

        # Caso contrário, compactar os arquivos em um ZIP
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for buffer, filename in zip(arquivos_gerados, nomes_relatorios):
                # Adicionar o conteúdo do buffer ao ZIP
                zipf.writestr(filename, buffer.getvalue())
        zip_buffer.seek(0)

        # Enviar o arquivo ZIP como resposta
        return send_file(zip_buffer, as_attachment=True, download_name=f"relatorios_{tipo}_{mes_ano}.zip", mimetype='application/zip')

    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

 #Histogramas

@bp_relatorios.route('/histograma', methods=['GET'])
def histograma():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    mes_ano = request.args.get('mes_ano')
    tipo = request.args.get('tipo')
    predio_id = request.args.get('predio_id')

    # Verificar acesso ao prédio
    allowed_predios = session.get('predio_ids', [])
    if session.get('role') != 'admin' and int(predio_id) not in allowed_predios:
        return jsonify({"status": "erro", "mensagem": "Acesso negado ao prédio."}), 403

    consumos = obter_consumos_por_mes(mes_ano, tipo, predio_id)
    faixas = agrupar_por_faixa(consumos)
    return jsonify(faixas)

def obter_consumos_por_mes(mes_ano, tipo, predio_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.consumo FROM consumos c
        JOIN apartamentos a ON c.apto_id = a.id
        WHERE c.mes_ano = ? AND c.tipo = ? AND a.predio_id = ?
    """, (mes_ano, tipo, predio_id))
    consumos = [row[0] for row in cursor.fetchall()]
    conn.close()
    return consumos

def agrupar_por_faixa(consumos, faixa=5):
    faixas = {}
    faixa_0 = 0  # 0 <= valor < 0.1
    faixa_01_5 = 0  # 0.1 <= valor < 5

    for valor in consumos:
        if 0 <= valor < 0.1:
            faixa_0 += 1
        elif 0.1 <= valor < 5:
            faixa_01_5 += 1
        else:
            limite_inf = (int((valor - 5) // faixa) * faixa) + 5
            limite_sup = limite_inf + faixa
            chave = f"{limite_inf}-{limite_sup}"
            faixas[chave] = faixas.get(chave, 0) + 1

    resultado = {}
    if faixa_0 > 0:
        resultado["0-0.1"] = faixa_0
    if faixa_01_5 > 0:
        resultado["0.1-5"] = faixa_01_5
    # Adiciona as demais faixas em ordem
    for k in sorted(faixas, key=lambda x: int(x.split('-')[0])):
        resultado[k] = faixas[k]
    return resultado


@bp_relatorios.route('/scatter_agua_gas', methods=['GET'])
def scatter_agua_gas():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    # Verificar se o usuário tem permissão para acessar relatórios avançados
    user_role = session.get('role')
    if user_role not in ('admin', 'admin_predio'):
        return jsonify({"status": "erro", "mensagem": "Acesso negado. Apenas administradores podem acessar este relatório."}), 403

    mes_ano = request.args.get('mes_ano')
    predio_id = request.args.get('predio_id')

    # Verificar acesso ao prédio
    allowed_predios = session.get('predio_ids', [])
    if user_role != 'admin' and int(predio_id) not in allowed_predios:
        return jsonify({"status": "erro", "mensagem": "Acesso negado ao prédio."}), 403

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Busca consumo de água e gás para cada apartamento do prédio no mês
    cursor.execute("""
        SELECT a.nome_apto, 
               MAX(CASE WHEN c.tipo = 'agua' THEN c.consumo END) as agua,
               MAX(CASE WHEN c.tipo = 'gas' THEN c.consumo END) as gas
        FROM consumos c
        JOIN apartamentos a ON c.apto_id = a.id
        WHERE c.mes_ano = ? AND a.predio_id = ?
        GROUP BY a.id
    """, (mes_ano, predio_id))
    dados = cursor.fetchall()
    conn.close()

        # Filtrar churrasqueiras e salões de festas
    nomes_excluir = {"churrasqueira", "churrasqueiras", "salão de festas", "salaodefestas"}
    filtrados = [
        row for row in dados
        if row[0].strip().lower().replace(" ", "") not in nomes_excluir
    ]
    # Retorna listas para o frontend
    return jsonify({
        "apartamentos": [row[0] for row in filtrados],
        "agua": [row[1] if row[1] is not None else 0 for row in filtrados],
        "gas": [row[2] if row[2] is not None else 0 for row in filtrados]
    })


@bp_relatorios.route('/historico_apto', methods=['GET'])
def historico_apto():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    apto_id = request.args.get('apto_id')

    # Verificar acesso ao apartamento
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT predio_id FROM apartamentos WHERE id = ?", (apto_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Apartamento não encontrado."}), 404
    predio_id = row[0]
    allowed_predios = session.get('predio_ids', [])
    if session.get('role') != 'admin' and predio_id not in allowed_predios:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Acesso negado ao apartamento."}), 403

    tipo = request.args.get('tipo')
    cursor.execute("""
        SELECT c.mes_ano, c.consumo, ct.valor, ct.desconto
        FROM consumos c
        LEFT JOIN consumo_tarifas ct ON c.id = ct.consumo_id
        WHERE c.apto_id = ? AND c.tipo = ?
        ORDER BY c.mes_ano
    """, (apto_id, tipo))
    dados = cursor.fetchall()
    conn.close()
    return jsonify({
        "labels": [row[0] for row in dados],
        "consumos": [row[1] for row in dados],
        "valores": [row[2] for row in dados],
        "descontos": [row[3] for row in dados]
    })


#agua e gas juntos no relatorio
@bp_relatorios.route('/historico_agua_gas', methods=['GET'])
def historico_agua_gas():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    apto_id = request.args.get('apto_id')

    # Verificar acesso ao apartamento
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT predio_id FROM apartamentos WHERE id = ?", (apto_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Apartamento não encontrado."}), 404
    predio_id = row[0]
    allowed_predios = session.get('predio_ids', [])
    if session.get('role') != 'admin' and predio_id not in allowed_predios:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Acesso negado ao apartamento."}), 403

    cursor.execute("""
        SELECT mes_ano,
               MAX(CASE WHEN tipo = 'agua' THEN consumo END) as consumo_agua,
               MAX(CASE WHEN tipo = 'gas' THEN consumo END) as consumo_gas,
               MAX(CASE WHEN tipo = 'agua' THEN leitura_atual END) as leitura_agua,
               MAX(CASE WHEN tipo = 'gas' THEN leitura_atual END) as leitura_gas
        FROM consumos
        WHERE apto_id = ?
        GROUP BY mes_ano
        ORDER BY mes_ano
    """, (apto_id,))
    dados = cursor.fetchall()
    conn.close()
    return jsonify({
        "labels": [row[0] for row in dados],
        "consumo_agua": [row[1] for row in dados],
        "consumo_gas": [row[2] for row in dados],
        "leitura_agua": dados[-1][3] if dados else None,
        "leitura_gas": dados[-1][4] if dados else None
    })

@bp_relatorios.route('/historico_apto_completo', methods=['GET'])
def historico_apto_completo():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    apto_id = request.args.get('apto_id')

    # Verificar acesso ao apartamento (através do prédio)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT predio_id FROM apartamentos WHERE id = ?", (apto_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Apartamento não encontrado."}), 404
    predio_id = row[0]
    allowed_predios = session.get('predio_ids', [])
    if session.get('role') != 'admin' and predio_id not in allowed_predios:
        conn.close()
        return jsonify({"status": "erro", "mensagem": "Acesso negado ao apartamento."}), 403

    cursor.execute("""
        SELECT mes_ano, tipo, leitura_anterior, leitura_atual, consumo, valor, desconto
        FROM consumos
        LEFT JOIN consumo_tarifas ON consumos.id = consumo_tarifas.consumo_id
        WHERE apto_id = ?
        ORDER BY mes_ano, tipo
    """, (apto_id,))
    rows = cursor.fetchall()
    conn.close()

    # Organizar os dados por mês
    historico = {}
    for row in rows:
        mes_ano, tipo, leitura_anterior, leitura_atual, consumo, valor, desconto = row
        if mes_ano not in historico:
            historico[mes_ano] = {}
        historico[mes_ano][tipo] = {
            "leitura_anterior": leitura_anterior,
            "leitura_atual": leitura_atual,
            "consumo": consumo,
            "valor": valor,
            "desconto": desconto
        }

    # Montar listas para frontend
    labels = sorted(historico.keys())
    agua = {"leitura_anterior": [], "leitura_atual": [], "consumo": [], "valor": [], "desconto": []}
    gas = {"leitura_anterior": [], "leitura_atual": [], "consumo": [], "valor": [], "desconto": []}

    for mes in labels:
        dados_agua = historico[mes].get("agua", {})
        dados_gas = historico[mes].get("gas", {})
        agua["leitura_anterior"].append(dados_agua.get("leitura_anterior"))
        agua["leitura_atual"].append(dados_agua.get("leitura_atual"))
        agua["consumo"].append(dados_agua.get("consumo"))
        agua["valor"].append(dados_agua.get("valor"))
        agua["desconto"].append(dados_agua.get("desconto"))
        gas["leitura_anterior"].append(dados_gas.get("leitura_anterior"))
        gas["leitura_atual"].append(dados_gas.get("leitura_atual"))
        gas["consumo"].append(dados_gas.get("consumo"))
        gas["valor"].append(dados_gas.get("valor"))
        gas["desconto"].append(dados_gas.get("desconto"))

    return jsonify({
        "labels": labels,
        "agua": agua,
        "gas": gas
    })
                   
@bp_relatorios.route('/heatmap_consumo', methods=['GET'])
def heatmap_consumo():
    predio_id = request.args.get('predio_id')
    tipo = request.args.get('tipo')
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.nome_apto, c.mes_ano, c.consumo, c.leitura_atual
        FROM consumos c
        JOIN apartamentos a ON c.apto_id = a.id
        WHERE a.predio_id = ? AND c.tipo = ?
        ORDER BY a.nome_apto, c.mes_ano
    """, (predio_id, tipo))
    dados = cursor.fetchall()
    conn.close()
    aptos = {}
    meses = set()
    leituras = {}
    for nome, mes, consumo, leitura in dados:
        if nome not in aptos:
            aptos[nome] = {}
        aptos[nome][mes] = consumo
        meses.add(mes)
        leituras[nome] = leitura  # última leitura encontrada para cada apto
    return jsonify({
        "apartamentos": list(aptos.keys()),
        "meses": sorted(list(meses)),
        "consumos": [[aptos[a].get(m, 0) for m in sorted(meses)] for a in aptos],
        "leituras": leituras
    })

@bp_relatorios.route('/multirelatorio', methods=['GET'])
def multirelatorio():
    if 'user_id' not in session:
        return jsonify({"status": "erro", "mensagem": "Login necessário."}), 401

    # Verificar se o usuário tem permissão para acessar relatórios avançados
    user_role = session.get('role')
    if user_role not in ('admin', 'admin_predio'):
        return jsonify({"status": "erro", "mensagem": "Acesso negado. Apenas administradores podem acessar este relatório."}), 403

    predio_id = request.args.get('predio_id')

    # Verificar acesso ao prédio
    allowed_predios = session.get('predio_ids', [])
    if user_role != 'admin' and int(predio_id) not in allowed_predios:
        return jsonify({"status": "erro", "mensagem": "Acesso negado ao prédio."}), 403

    mes_ano = request.args.get('mes_ano')
    tipo = request.args.get('tipo')  # agua, gas, agua_gas
    tipo_relatorio = request.args.get('tipo_relatorio')
    x = float(request.args.get('x', 0))
    y = float(request.args.get('y', 0))
    k = float(request.args.get('k', 0))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.nome_apto,
               MAX(CASE WHEN c.tipo = 'agua' THEN c.leitura_atual END) as leitura_agua,
               MAX(CASE WHEN c.tipo = 'agua' THEN c.consumo END) as consumo_agua,
               MAX(CASE WHEN c.tipo = 'gas' THEN c.leitura_atual END) as leitura_gas,
               MAX(CASE WHEN c.tipo = 'gas' THEN c.consumo END) as consumo_gas
        FROM consumos c
        JOIN apartamentos a ON c.apto_id = a.id
        WHERE c.mes_ano = ? AND a.predio_id = ?
        GROUP BY a.id
    """, (mes_ano, predio_id))
    dados = cursor.fetchall()
    resultados = []
    for row in dados:
        nome, l_agua, c_agua, l_gas, c_gas = row
        # Unidades sem consumo
        if tipo_relatorio == "sem_consumo":
            if tipo == "agua" and (c_agua is None or c_agua < 0.1):
                resultados.append({"nome_apto": nome, "leitura_agua": l_agua, "consumo_agua": c_agua})
            elif tipo == "gas" and (c_gas is None or c_gas < 0.1):
                resultados.append({"nome_apto": nome, "leitura_gas": l_gas, "consumo_gas": c_gas})
            elif tipo == "agua_gas" and ((c_agua is None or c_agua < 0.1) or (c_gas is None or c_gas < 0.1)):
                resultados.append({
                    "nome_apto": nome,
                    "leitura_agua": l_agua, "consumo_agua": c_agua,
                    "leitura_gas": l_gas, "consumo_gas": c_gas
                })
        # Consumo abaixo de um limiar
        elif tipo_relatorio == "consumo_abaixo":
            if tipo == "agua" and c_agua is not None and c_agua < y:
                resultados.append({"nome_apto": nome, "leitura_agua": l_agua, "consumo_agua": c_agua})
            elif tipo == "gas" and c_gas is not None and c_gas < y:
                resultados.append({"nome_apto": nome, "leitura_gas": l_gas, "consumo_gas": c_gas})
            elif tipo == "agua_gas" and (
                (c_agua is not None and c_agua < y) or (c_gas is not None and c_gas < y)
            ):
                resultados.append({
                    "nome_apto": nome,
                    "leitura_agua": l_agua, "consumo_agua": c_agua,
                    "leitura_gas": l_gas, "consumo_gas": c_gas
                })
        # Consumo acima de um limiar
        elif tipo_relatorio == "consumo_acima":
            if tipo == "agua" and c_agua is not None and c_agua > x:
                resultados.append({"nome_apto": nome, "leitura_agua": l_agua, "consumo_agua": c_agua})
            elif tipo == "gas" and c_gas is not None and c_gas > x:
                resultados.append({"nome_apto": nome, "leitura_gas": l_gas, "consumo_gas": c_gas})
            elif tipo == "agua_gas" and (
                (c_agua is not None and c_agua > x) or (c_gas is not None and c_gas > x)
            ):
                resultados.append({
                    "nome_apto": nome,
                    "leitura_agua": l_agua, "consumo_agua": c_agua,
                    "leitura_gas": l_gas, "consumo_gas": c_gas
                })
        # Água = 0 e Gás > 0
        elif tipo_relatorio == "agua_zero_gas_pos":
            if (c_agua is None or c_agua < 0.1) and (c_gas is not None and c_gas > 0.1):
                resultados.append({
                    "nome_apto": nome,
                    "leitura_agua": l_agua, "consumo_agua": c_agua,
                    "leitura_gas": l_gas, "consumo_gas": c_gas
                })
        # Relação Gás/Água > K
        elif tipo_relatorio == "gas_agua_relacao":
            if c_agua is not None and c_agua > 0 and c_gas is not None and (c_gas / c_agua > k):
                resultados.append({
                    "nome_apto": nome,
                    "leitura_agua": l_agua, "consumo_agua": c_agua,
                    "leitura_gas": l_gas, "consumo_gas": c_gas
                })
            elif c_agua is not None and c_agua == 0 and c_gas is not None and c_gas > 0:
                resultados.append({
                    "nome_apto": nome,
                    "leitura_agua": l_agua, "consumo_agua": c_agua,
                    "leitura_gas": l_gas, "consumo_gas": c_gas
                })
    conn.close()
    return jsonify({"resultados": resultados})