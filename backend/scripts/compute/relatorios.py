import sqlite3
import json
import os
from datetime import datetime, timedelta

from scripts.relatorios import relatorio_pdf 

from config import DB_PATH

def gerar_relatorio_unidade(mes, id_predio, tipo, apto=None):
    """
    Gera o relatório para um apartamento específico ou para todos os apartamentos de um prédio.
    :param mes: Mês no formato YYYY-MM.
    :param id_predio: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param apto: Nome do apartamento (opcional). Se None, gera relatórios para todos os apartamentos.
    :return: Lista de caminhos dos arquivos PDF gerados.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    template_path= get_template_path(cursor, id_predio, "unidade")

    

    # Buscar dados do condomínio (uma vez, pois é igual para todas as unidades)
    dados_condo = buscar_dados_condominio(cursor, id_predio, tipo, mes)
    dados_condo = [str(valor) for valor in dados_condo]

    titulo = "DEMONSTRATIVO DE CONSUMO MENSAL DE ÁGUA E ESGOTO"
    if tipo == "gas":
        titulo = "DEMONSTRATIVO DE CONSUMO MENSAL DE GÁS"

    titulos_condo = ["Leitura Anterior", "Leitura Atual", "Consumo (m^3)", "Faturado (m^3)", "Saldo (m^3)", "Valor Faturado"]
    titulos_unidade = ["Leitura Anterior", "Leitura Atual", "Consumo", "Tarifa Base", "Desconto Tarifa", "Valor Final"]
    notas = "- Tarifa Base: Valor da tarifa calculada pela tabela da CAGEPA.\n - Desconto Tarifa: Desconto mensal sobre a tarifa minima apurado para o mês.\n - Valor Final: valor a pagar. " \

    # Lista para armazenar os caminhos dos PDFs gerados
    arquivos_gerados = []
    nomes_relatorios = []
    
    # print(f"[INFO] Template: {template_path}")      
    # print(f"[INFO] Imagem: {image_path}")
    # print(f"[INFO] Arquivo de saída: {outfile}")
    # print(f"[INFO] Dados do condomínio: {dados_condo}") 


    if apto:
        # Gerar relatório para um apartamento específico
        try:
            print(f"[INFO] Gerando relatório para o apto {apto}, mês {mes}, tipo {tipo}.")
                # Buscar o template
            image_path = get_image_path(cursor, mes, id_predio, tipo, apto)

            #outfile = os.path.join(os.path.dirname(__file__), "..", "relatorios", f"relatorio_{tipo}_{apto}_{mes}.pdf")

            dados_unidade = buscar_dados_unidade(cursor, id_predio, tipo, mes, apto)
            consumo_historico = buscar_ultimos_consumos(cursor, id_predio, tipo, apto, mes) 
            
            dados_unidade = [str(valor) for valor in dados_unidade]
            observacoes ="NAda a dizer"

            print(f"[INFO] Dados da unidade: {dados_unidade}")
            print(f"[INFO] Consumo histórico: {consumo_historico}")

            outfile = relatorio_pdf.generate_pdf( template_path, apto, mes, 
                                       titulo, notas, observacoes, titulos_condo, titulos_unidade,
                                       dados_condo, dados_unidade,  image_path, consumo_historico )
            arquivos_gerados.append(outfile)
            nomes_relatorios.append(f"relatorio_{tipo}_{apto}_{mes}.pdf")
            print(f"[INFO] Relatório gerado para o apartamento {apto}")
        except ValueError as e:
            print(f"[ERRO] {e}")
    else:
        # Buscar todos os apartamentos do prédio
        cursor.execute("""
            SELECT nome_apto
            FROM apartamentos
            WHERE predio_id = ?
        """, (id_predio,))
        apartamentos = cursor.fetchall()

        if not apartamentos:
            print(f"[ERRO] Nenhum apartamento encontrado para o prédio {id_predio}.")
        else:
            total_apartamentos = len(apartamentos)
            for i, (nome_apto,) in enumerate(apartamentos):
                try:
                    print(f"[INFO] Gerando relatório para o apto {nome_apto}, mês {mes}, tipo {tipo}.")
                    image_path = get_image_path(cursor, mes, id_predio, tipo, nome_apto)

                    dados_unidade = buscar_dados_unidade(cursor, id_predio, tipo, mes, nome_apto)
                    consumo_historico = buscar_ultimos_consumos(cursor, id_predio, tipo, nome_apto, mes) 
                    
                    dados_unidade = [str(valor) for valor in dados_unidade]
                    observacoes ="Nada a dizer"

                    pdf_buffer = relatorio_pdf.generate_pdf( template_path, nome_apto, mes, 
                                       titulo, notas, observacoes, titulos_condo, titulos_unidade,
                                       dados_condo, dados_unidade,  image_path, consumo_historico )
                    arquivos_gerados.append(pdf_buffer)
                    nomes_relatorios.append(f"relatorio_{tipo}_{nome_apto}_{mes}.pdf")
                    print(f"[INFO] Relatório gerado para o apartamento {nome_apto}")
                except ValueError as e:
                    print(f"[ERRO] {e}")

                # Calcular progresso e enviar atualização
                progresso = int(((i + 1) / total_apartamentos) * 100)
                #yield progresso, [], []

    conn.close()
    return arquivos_gerados, nomes_relatorios  # Finalizar com 100%



def buscar_dados_condominio(cursor, id_predio, tipo, mes):
    """
    Busca os dados do condomínio no banco de dados.
    :param cursor: Cursor do banco de dados.
    :param id_predio: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param mes: Mês no formato YYYY-MM.
    :return: Lista com os dados do condomínio.
    """
    cursor.execute("""
        SELECT leitura_anterior, leitura_atual, volume_faturado, valor_total, volume_residual
        FROM contas_prediais
        WHERE predio_id = ? AND tipo = ? AND mes_ano = ?
    """, (id_predio, tipo, mes))
    resultado = cursor.fetchone()

    if resultado:
        leitura_anterior, leitura_atual, volume_faturado, valor_total, volume_residual = resultado
        return [leitura_anterior, leitura_atual, volume_faturado+volume_residual, volume_faturado, volume_residual, valor_total]
    else:
        raise ValueError(f"Nenhum dado encontrado para o prédio {id_predio}, tipo {tipo}, mês {mes}.")



def buscar_dados_unidade(cursor, id_predio, tipo, mes, apto):
    """
    Busca os dados de uma unidade específica no banco de dados.
    :param cursor: Cursor do banco de dados.
    :param id_predio: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param mes: Mês no formato YYYY-MM.
    :param apto: Nome do apartamento.
    :return: Lista com os dados da unidade.
    """
    cursor.execute("""
        SELECT 
            c.leitura_anterior, 
            c.leitura_atual, 
            c.consumo,             
            (ct.valor + ct.desconto) AS tarifa_base, 
            ct.desconto AS desconto_tarifa, 
            ct.valor AS valor_final,
            c.observacao
        FROM consumos c
        JOIN consumo_tarifas ct ON c.id = ct.consumo_id
        JOIN apartamentos a ON a.id = c.apto_id
        WHERE a.predio_id = ? AND c.tipo = ? AND c.mes_ano = ? AND a.nome_apto = ?
    """, (id_predio, tipo, mes, apto))
    resultado = cursor.fetchone()

    if resultado:
        return list(resultado)
    else:
        raise ValueError(f"Nenhum dado encontrado para o apartamento {apto}, tipo {tipo}, mês {mes}.")


def buscar_ultimos_consumos(cursor, id_predio, tipo, apto, mes):
    """
    Busca os 6 últimos consumos (mês e valor) para um apartamento específico.
    :param cursor: Cursor do banco de dados.
    :param id_predio: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param apto: Nome do apartamento.
    :param mes: Mês no formato YYYY-MM.
    :return: Lista de dicionários com os meses e consumos.
    """
    # Calcular os últimos 6 meses
    meses = [(datetime.strptime(mes, "%Y-%m") - timedelta(days=30 * i)).strftime("%Y-%m") for i in range(6)][::-1]

    # Buscar os consumos para os meses calculados
    cursor.execute(f"""
        SELECT c.mes_ano, c.consumo
        FROM consumos c
        JOIN apartamentos a ON c.apto_id = a.id
        WHERE a.predio_id = ? AND c.tipo = ? AND a.nome_apto = ? AND c.mes_ano IN ({','.join(['?'] * len(meses))})
        ORDER BY c.mes_ano ASC
    """, (id_predio, tipo, apto, *meses))
    resultados = cursor.fetchall()

    # Criar um array com os meses e consumos
    consumos = []
    for mes in meses:
        consumo = next((r[1] for r in resultados if r[0] == mes), 0)  # Se não houver consumo, retorna 0
        consumos.append({"mes": str(mes), "consumo": consumo})

    return consumos


def get_image_path(mes, id_predio, tipo, apto):
    """
    Localiza o caminho da imagem de um medidor com base no mês, ID do prédio, tipo e apartamento.
    :param mes: Mês no formato 'YYYY-MM'.
    :param id_predio: ID do prédio.
    :param tipo: Tipo do medidor ('agua' ou 'gas').
    :param apto: Nome do apartamento (ex.: '101A').
    :return: Caminho completo da imagem ou None se não encontrada.
    """
    # Caminho base onde as imagens estão armazenadas
    base_path = "d:/ORQUIDEAS/medidores_app/imagens_medidores"

    # Converter o formato do mês para o formato da pasta (ex.: '2025-02')
    ano, mes_num = mes.split("-")
    pasta_mes = f"{ano}-{mes_num}"

    # Nome esperado do arquivo
    nome_arquivo = f"{tipo.capitalize()}-{apto}-{pasta_mes}.jpg"

    # Caminho completo da pasta do tipo de medidor
    pasta_tipo = os.path.join(base_path, f"predio_{id_predio}", tipo, pasta_mes)

    # Caminho completo do arquivo
    caminho_imagem = os.path.join(pasta_tipo, nome_arquivo)

    # Verificar se o arquivo existe
    if os.path.exists(caminho_imagem):
        return caminho_imagem
    else:
        print(f"[INFO] Imagem não encontrada: {caminho_imagem}")
        return None

def gerar_relatorio_test():

    # Caminho do template
    template_path = os.path.join(os.path.dirname(__file__), "..", "relatorios", "template-ods-agua.pdf")
    outfile = os.path.join(os.path.dirname(__file__), "..", "relatorios", "resultado-2025.pdf")
    apto = "104A"
    mes = "ABR/2024"
    dados_condo = ["10003", "100015", "1202", "222", "112", "36000"]
    dados_unidade = ["103", "115", "12", "91.6", "20.1", "71.5"]
    msg = "Existe uma diferença de valores entre a fatura total enviada pela Cagepa..."
    image_path = os.path.join(os.path.dirname(__file__), "..", "relatorios", "Agua-104A-12-03-2025.jpg")
    meses = ['Dez/23', 'Jan/24', 'Fev/24', 'Mar/24', 'Abr/24', 'Mai/24']
    consumos = [(13.3, 6.8, 16.1, 13.4, 12.2, 11.1)]

    relatorio_pdf.generate_pdf(outfile, template_path, apto, mes, dados_condo, dados_unidade, msg, image_path, meses, consumos)




def get_template_path(cursor, predio_id, categoria):
    """
    Retorna o caminho completo de um template de PDF.
    :param cursor: Cursor do banco de dados.
    :param predio_id: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param categoria: Categoria do template ('predio' ou 'unidade').
    :return: Caminho completo do template.
    """
    # Buscar os nomes dos templates no banco de dados
    cursor.execute("""
        SELECT template_predio, template_unidades
        FROM paths
        WHERE predio_id = ?
    """, (predio_id,))
    resultado = cursor.fetchone()

    if not resultado:
        raise ValueError(f"Nenhum template encontrado para o prédio {predio_id}.")

    # Escolher o template com base na categoria
    template_name = resultado[0] if categoria == "predio" else resultado[1]

    # Caminho base dos templates
    base_templates_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../templates/"))

    # Caminho completo do template
    template_path = os.path.join(base_templates_path, template_name)

    if os.path.exists(template_path):
        return template_path
    else:
        raise FileNotFoundError(f"Template não encontrado: {template_path}")
    
def get_image_path(cursor, mes, predio_id, tipo, apto):
    """
    Retorna o caminho completo de uma imagem de registro.
    :param cursor: Cursor do banco de dados.
    :param mes: Mês no formato 'YYYY-MM'.
    :param predio_id: ID do prédio.
    :param tipo: Tipo do medidor ('agua' ou 'gas').
    :param apto: Nome do apartamento (ex.: '101A').
    :return: Caminho completo da imagem ou None se não encontrada.
    """
    # Buscar a pasta base dos registros no banco de dados
    cursor.execute("""
        SELECT registros_path
        FROM paths
        WHERE predio_id = ?
    """, (predio_id,))
    resultado = cursor.fetchone()

    if not resultado:
        raise ValueError(f"Nenhuma configuração de registros encontrada para o prédio {predio_id}.")

    registros_path = resultado[0]

    # Converter o formato do mês para o formato da pasta (ex.: '2025-02')
    ano, mes_num = mes.split("-")


    tipoC = f"{tipo.capitalize()}"
    pasta_mes = f"{tipoC}-{mes_num}-{ano}"

    pasta_tipo = os.path.join(registros_path, tipoC, pasta_mes)

    if not os.path.exists(pasta_tipo):
        print(f"[INFO] Pasta não encontrada: {pasta_tipo}")
        return None

    # Listar arquivos na pasta e buscar o primeiro que contenha o número do apartamento
    for arquivo in os.listdir(pasta_tipo):
        if apto in arquivo and arquivo.lower().endswith(('.jpg', '.jpeg')):
            return os.path.join(pasta_tipo, arquivo)    

    print(f"[INFO] Nenhuma imagem encontrada para o apartamento {apto} na pasta {pasta_tipo}.")
    return None