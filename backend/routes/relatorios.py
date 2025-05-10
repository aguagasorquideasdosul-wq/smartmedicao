from flask import Blueprint, Response, request, jsonify, send_file
import sqlite3
import os
import zipfile
import io
from config import DB_PATH
from scripts.compute.relatorios import gerar_relatorio_unidade  # Ajuste o caminho conforme necessário
import time

# Criação do Blueprint
bp_relatorios = Blueprint('bp_relatorios', __name__, url_prefix='/api/relatorios')



@bp_relatorios.route('/gerar', methods=['POST'])
def gerar_relatorio_predial():
    try:
        #Obter os dados da requisição
        data = request.get_json()
        predio_id = data.get('predio_id')
        mes_ano = data.get('mes_ano')
        tipo = data.get('tipo')
        apto = data.get('apto')

        # Gerar os relatórios
        arquivos_gerados, nomes_relatorios = gerar_relatorio_unidade(mes_ano, predio_id, tipo, apto)

        if not arquivos_gerados:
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
    

