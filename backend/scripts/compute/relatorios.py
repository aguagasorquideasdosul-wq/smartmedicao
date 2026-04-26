import json
import os
import io 
import xlsxwriter  # Biblioteca para gerar arquivos XLS
from datetime import datetime, timedelta
from decimal import Decimal

from backend.db import get_connection
from scripts.relatorios import relatorio_pdf 

def gerar_relatorio_unidade(mes, id_predio, tipo, apto=None, callback=None):
    """
    Gera o relatório para um apartamento específico ou para todos os apartamentos de um prédio.
    :param mes: Mês no formato YYYY-MM.
    :param id_predio: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param apto: Nome do apartamento (opcional). Se None, gera relatórios para todos os apartamentos.
    :return: Lista de caminhos dos arquivos PDF gerados.
    """
    conn = get_connection()
    cursor = conn.cursor()

    template_path= get_template_path(cursor, id_predio, "unidade")   

    # Buscar dados do condomínio (uma vez, pois é igual para todas as unidades)
    dados_condo = buscar_dados_condominio(cursor, id_predio, tipo, mes)
    dados_condo = [str(valor) for valor in dados_condo]

    if tipo == "gas":
        # Para gás, remover o último elemento (volume_residual) e manter apenas 5 elementos
        dados_condo[4] = "" # dados_condo[:5]

    titulo = "DEMONSTRATIVO DE CONSUMO MENSAL DE ÁGUA E ESGOTO"

    titulos_condo = ["Leitura Anterior", "Leitura Atual", "Consumo (m^3)", "Faturado (m^3)", "Saldo (m^3)", "Valor Faturado"]
    titulos_unidade = ["Leitura Anterior", "Leitura Atual", "Consumo", "Tarifa Base", "Desconto Tarifa", "Valor Final"]
    notas = "- Tarifa Base: Valor da tarifa calculada pela tabela da CAGEPA.\n - Desconto Tarifa: Desconto mensal sobre a tarifa mínima da CAGEPA. O valor pode variar mês a mês pois depende do consumo global do prédio."

    if tipo == "gas":
        titulo = "DEMONSTRATIVO DE CONSUMO MENSAL DE GÁS"
        titulos_condo = ["Leitura Anterior", "Leitura Atual", "Consumo (m^3)", "Faturado (m^3)", "","Valor Faturado"]
        titulos_unidade = ["Leitura Anterior", "Leitura Atual", "Consumo",  "Valor (m^3)", "", "Valor Total"]
        notas = "- Valor (m^3): é o valor do m^3 de gás, calculado dividindo o valor total da fatura pelo Somatorio de Consumos de todos os medidores instalados."


    # Lista para armazenar os caminhos dos PDFs gerados
    arquivos_gerados = []
    nomes_relatorios = []
    
    if apto:
        # Gerar relatório para um apartamento específico
        try:
            print(f"[INFO] Gerando relatório para o apto {apto}, mês {mes}, tipo {tipo}.")
                # Buscar o template
            image_path = get_image_path(cursor, mes, id_predio, tipo, apto)
            print(f"[INFO] Validando image path: {image_path} ")
            dados_unidade = buscar_dados_unidade(cursor, id_predio, tipo, mes, apto)
            consumo_historico = buscar_ultimos_consumos(cursor, id_predio, tipo, apto, mes) 
            
            # Extrair detalhe_json antes de converter para string
            detalhe_json = dados_unidade[7] if len(dados_unidade) > 7 else "{}"
            
            dados_unidade = [str(valor) for valor in dados_unidade]
            
            # Arredondar tarifa_base para 2 casas decimais (índice 3) - já como string
            if len(dados_unidade) > 3:
                try:
                    dados_unidade[3] = f"{float(dados_unidade[3]):.2f}"
                except (ValueError, TypeError):
                    pass  # Manter valor original se não conseguir converter
            if dados_unidade[6] == "None":
                dados_unidade[6] = ""
            observacoes = dados_unidade[6]  # Observação real está no índice 6
            dados_unidade = dados_unidade[:6]  # Remover observacoes e detalhe_json, manter apenas os 6 primeiros campos
            
            if tipo == "gas":
                # Para gás, usar o preco_unitario do detalhe_json
                try:
                    detalhe_data = json.loads(detalhe_json) if detalhe_json else {}
                    preco_unitario = detalhe_data.get("preco_unitario", 0)
                    valor_unitario = f"{preco_unitario:.2f}" if preco_unitario != 0 else "0.00"
                except (json.JSONDecodeError, ValueError):
                    # Fallback para cálculo se JSON estiver corrompido
                    consumo_val = float(dados_unidade[2])
                    valor_val = float(dados_unidade[5])
                    valor_unitario = f"{valor_val / consumo_val:.2f}" if consumo_val != 0 else "0.00"
                
                dados_unidade = [dados_unidade[0], dados_unidade[1], dados_unidade[2], valor_unitario, "", dados_unidade[5]]
            print(f"[INFO] Consumo histórico: {consumo_historico}")
            
            outfile = relatorio_pdf.generate_pdf( template_path, apto, mes, 
                                       titulo, notas, observacoes, titulos_condo, titulos_unidade,
                                       dados_condo, dados_unidade,  image_path, consumo_historico )
            arquivos_gerados.append(outfile)
            nomes_relatorios.append(f"relatorio_{tipo}_{apto}_{mes}.pdf")
            print(f"[INFO] Relatório gerado para o apartamento {apto}")
        except ValueError as e:
            print(f"[ERRO] {e}")

        # Atualizar progresso final
        if callback:
            callback(100)    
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
                    
                    # Extrair detalhe_json antes de converter para string
                    detalhe_json = dados_unidade[7] if len(dados_unidade) > 7 else "{}"
                    
                    dados_unidade = [str(valor) for valor in dados_unidade]
                    
                    # Arredondar tarifa_base para 2 casas decimais (índice 3) - já como string
                    if len(dados_unidade) > 3:
                        try:
                            dados_unidade[3] = f"{float(dados_unidade[3]):.2f}"
                        except (ValueError, TypeError):
                            pass  # Manter valor original se não conseguir converter
                    if dados_unidade[6] == "None":
                        dados_unidade[6] = ""
                    observacoes = dados_unidade[6]  # Observação real está no índice 6
                    dados_unidade = dados_unidade[:6]  # Remover observacoes e detalhe_json, manter apenas os 6 primeiros campos
                    
                    if tipo == "gas":
                        # Para gás, usar o preco_unitario do detalhe_json
                        try:
                            detalhe_data = json.loads(detalhe_json) if detalhe_json else {}
                            preco_unitario = detalhe_data.get("preco_unitario", 0)
                            valor_unitario = f"{preco_unitario:.2f}" if preco_unitario != 0 else "0.00"
                        except (json.JSONDecodeError, ValueError):
                            # Fallback para cálculo se JSON estiver corrompido
                            consumo_val = float(dados_unidade[2])
                            valor_val = float(dados_unidade[5])
                            valor_unitario = f"{valor_val / consumo_val:.2f}" if consumo_val != 0 else "0.00"
                        
                        dados_unidade = [dados_unidade[0], dados_unidade[1], dados_unidade[2], valor_unitario, "", dados_unidade[5]]

                    pdf_buffer = relatorio_pdf.generate_pdf( template_path, nome_apto, mes, 
                                       titulo, notas, observacoes, titulos_condo, titulos_unidade,
                                       dados_condo, dados_unidade,  image_path, consumo_historico )
                    arquivos_gerados.append(pdf_buffer)
                    nomes_relatorios.append(f"relatorio_{tipo}_{nome_apto}_{mes}.pdf")
                    print(f"[INFO] Relatório gerado para o apartamento {nome_apto}")
                except ValueError as e:
                    print(f"[ERRO] {e}")

                # Calcular progresso e chamar o callback
                progresso = int(((i + 1) / total_apartamentos) * 100)
                if callback:
                    callback(progresso)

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
            c.observacao,
            ct.detalhe_json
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
    Retorna URL do R2 se disponível, senão None.
    :param mes: Mês no formato 'YYYY-MM'.
    :param id_predio: ID do prédio.
    :param tipo: Tipo do medidor ('agua' ou 'gas').
    :param apto: Nome do apartamento (ex.: '101A').
    :return: URL da imagem ou None se não encontrada.
    """
    try:
        from backend.db import get_connection

        conn = get_connection()
        cursor = conn.cursor()

        # Buscar imagem no banco baseada no mês e apartamento
        cursor.execute("""
            SELECT li.url
            FROM leitura_imagens li
            JOIN leituras l ON li.leitura_id = l.id
            JOIN apartamentos a ON l.apto_id = a.id
            WHERE a.predio_id = ?
              AND LOWER(a.nome_apto) = LOWER(?)
              AND LOWER(l.tipo) = LOWER(?)
              AND l.mes_ano = ?
            ORDER BY li.criado_em DESC
            LIMIT 1
        """, (id_predio, apto, tipo, mes))

        result = cursor.fetchone()
        conn.close()

        if result:
            return result[0]  # URL da imagem

    except Exception as e:
        print(f"[INFO] Erro ao buscar imagem no banco: {e}")

    # Fallback: tentar caminho local (para desenvolvimento)
    try:
        base_path = "d:/ORQUIDEAS/medidores_app/imagens_medidores"
        ano, mes_num = mes.split("-")
        pasta_mes = f"{mes_num}-{ano}"
        nome_arquivo = f"{tipo.capitalize()}-{apto}-{pasta_mes}.jpg"
        pasta_tipo = os.path.join(base_path, f"predio_{id_predio}", tipo, pasta_mes)
        caminho_imagem = os.path.join(pasta_tipo, nome_arquivo)

        if os.path.exists(caminho_imagem):
            return caminho_imagem
    except:
        pass

    print(f"[INFO] Imagem não encontrada para {tipo} {apto} {mes}")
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
    print("path encontrado:", template_path)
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

def coletar_dados_relatorio_global(mes, id_predio, tipo, apto_ids=None):
    """
    Coleta e retorna os dados necessários para o relatório global como dict.
    Reutilizável tanto para a geração de XLS quanto para visualização em JSON.
    :param apto_ids: Lista opcional de IDs de apartamentos para filtrar (para moradores)
    """
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Buscar dados das unidades consumidoras
        print(f"[INFO] Buscando dados das unidades consumidoras para o prédio {id_predio}, mês {mes}, tipo {tipo}.")
        unidades = buscar_dados_unidades_global(cursor, id_predio, tipo, mes, apto_ids)

        if not unidades:
            raise ValueError(f"Nenhum dado encontrado para o prédio {id_predio}, tipo {tipo}, mês {mes}.")

        # Buscar informações do condomínio
        cursor.execute("""
            SELECT nome, sindico
            FROM predios
            WHERE id = ?
        """, (id_predio,))
        resultado = cursor.fetchone()
        if not resultado:
            raise ValueError(f"Nenhum dado encontrado para o prédio {id_predio}.")
        nome_predio, sindico = resultado



        # Converter mês YYYY-MM para data válida no primeiro dia do mês
        try:
            mes_data = datetime.strptime(mes, "%Y-%m").date()
        except ValueError:
            raise ValueError(f"Formato de mês inválido: {mes}. Use YYYY-MM.")

        mes_data_str = mes_data.isoformat()

        # Buscar faixas tarifárias
        cursor.execute("""
            SELECT faixa_inicio, faixa_fim, preco, acumulado
            FROM tarifas
            WHERE predio_id = ? AND tipo = ? AND data_inicio <= ? AND (data_fim IS NULL OR data_fim >= ?)
            ORDER BY faixa_inicio
        """, (id_predio, tipo, mes_data_str, mes_data_str))
        tarifas = []
        for row in cursor.fetchall():
            faixa_inicio, faixa_fim, preco, acumulado = row
            valor_base = acumulado if acumulado is not None else 0
            valor_adicional = preco
            tarifas.append({
                "faixa_inicio": faixa_inicio,
                "faixa_fim": faixa_fim,
                "valor_base": valor_base,
                "valor_adicional": valor_adicional
            })

        # Calcular o desconto da tarifa mínima (se aplicável)
        desconto_tarifa_minima = unidades[0]["desconto"] if unidades and "desconto" in unidades[0] else None

        # Calcular o valor do m³ (apenas para gás)
        preco_m3 = None
        if tipo == "gas":
            consumo_total = sum(u["consumo"] for u in unidades)
            fatura_total = buscar_fatura(cursor, id_predio, tipo, mes)
            if consumo_total > 0 and fatura_total is not None:
                preco_m3 = round(fatura_total / consumo_total, 4)

        # Determinar o método tarifário
        metodo_tarifario = "Tarifa Mínima" if tipo == "agua" and desconto_tarifa_minima else "Faixa Linear"

        # Consumo total das unidades
        consumo_total_unidades = sum(u["consumo"] for u in unidades)

        # Buscar dados da fatura da concessionária (os 6 últimos campos)
        cursor.execute("""
            SELECT leitura_anterior, leitura_atual, volume_faturado, valor_total, volume_residual
            FROM contas_prediais
            WHERE predio_id = ? AND tipo = ? AND mes_ano <= ?
            ORDER BY mes_ano DESC
            LIMIT 5
        """, (id_predio, tipo, mes))
        fatura_concessionaria = cursor.fetchall()

        dados_condominio = {
            "nome": nome_predio,
            "sindico": sindico,
            "data": mes,
            "fatura_concessionaria": fatura_concessionaria,
            "consumo_total_unidades": consumo_total_unidades
        }

        # Configurar os títulos das colunas
        titulos = ["Unidade", "Leitura Anterior", "Leitura Atual", "Consumo", "Valor", "Desconto"]

        return {
            "unidades": unidades,
            "dados_condominio": dados_condominio,
            "tarifas": tarifas,
            "desconto_tarifa_minima": desconto_tarifa_minima,
            "preco_m3": preco_m3,
            "metodo_tarifario": metodo_tarifario,
            "consumo_total_unidades": consumo_total_unidades,
            "titulos": titulos,
            "tipo_relatorio": f"Consumo de {tipo.capitalize()}"
        }
    except Exception as e:
        print(f"[ERRO] Erro ao coletar dados do relatório global: {e}")
        raise e
    
    finally:
        conn.close()

def gerar_relatorio_global(mes, id_predio, tipo, callback=None):
    """
    Gera o relatório global do prédio em formato XLS reusando coletar_dados_relatorio_global.
    
    """
    try:   
        # coletar dados
        dados = coletar_dados_relatorio_global(mes, id_predio, tipo)

        unidades = dados["unidades"]
        titulos = dados["titulos"]
        dados_condominio = dados["dados_condominio"]
        tarifas = dados["tarifas"]
        desconto_tarifa_minima = dados["desconto_tarifa_minima"]
        preco_m3 = dados["preco_m3"]
        tipo_relatorio = dados["tipo_relatorio"]
        metodo_tarifario = dados["metodo_tarifario"]        

        # Gerar o arquivo XLS
        print(f"[INFO] Gerando o relatório global em XLS.")
        xls_buffer = gerar_relatorio_xls(
            unidades,
            titulos,
            dados_condominio,
            tarifas,
            desconto_tarifa_minima=desconto_tarifa_minima,
            preco_m3=preco_m3,
            tipo_relatorio=f"Consumo de {tipo.capitalize()}",
            metodo_tarifario=metodo_tarifario
        )

        # Retornar o buffer do arquivo XLS
        return xls_buffer

    except Exception as e:
        print(f"[ERRO] Erro ao gerar o relatório global: {e}")
        raise e

    # finally:
    #     conn.close()

def buscar_fatura(cursor, id_predio, tipo, mes):
    """
    Busca o valor total da fatura predial no banco de dados.
    :param cursor: Cursor do banco de dados.
    :param id_predio: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param mes: Mês no formato YYYY-MM.
    :return: Valor total da fatura ou None se não encontrado.
    """
    cursor.execute("""
        SELECT valor_total
        FROM contas_prediais
        WHERE predio_id = ? AND tipo = ? AND mes_ano = ?
    """, (id_predio, tipo, mes))
    resultado = cursor.fetchone()

    if resultado:
        return resultado[0]  # Retorna o valor total da fatura
    else:
        print(f"[ERRO] Fatura predial não encontrada para o prédio {id_predio}, tipo {tipo}, mês {mes}.")
        return None

# def gerar_relatorio_global(mes, id_predio, tipo, callback=None):
#     """
#     Gera o relatório global do prédio em formato XLS.
#     :param mes: Mês no formato YYYY-MM.
#     :param id_predio: ID do prédio.
#     :param tipo: Tipo de conta ('agua' ou 'gas').
#     :param callback: Função de callback para atualizar o progresso.
#     :return: Buffer do arquivo XLS gerado.
#     """
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()

#     try:
#         # Buscar dados das unidades consumidoras
#         print(f"[INFO] Buscando dados das unidades consumidoras para o prédio {id_predio}, mês {mes}, tipo {tipo}.")
#         unidades = buscar_dados_unidades_global(cursor, id_predio, tipo, mes)

#         if not unidades:
#             raise ValueError(f"Nenhum dado encontrado para o prédio {id_predio}, tipo {tipo}, mês {mes}.")

#         # Configurar os títulos das colunas
#         titulos = ["Unidade", "Leitura Anterior", "Leitura Atual", "Consumo", "Valor", "Desconto"]

#         min = unidades[0]["desconto"] if unidades[0]["desconto"] else 0
#         # Gerar o arquivo XLS
#         print(f"[INFO] Gerando o relatório global em XLS.")
#         xls_buffer = gerar_relatorio_xls(unidades, titulos, desconto_tarifa_minima=min, preco_m3=None)

#         # Retornar o buffer do arquivo XLS
#         return xls_buffer

#     except Exception as e:
#         print(f"[ERRO] Erro ao gerar o relatório global: {e}")
#         raise e

#     finally:
#         conn.close()

def buscar_dados_unidades_global(cursor, id_predio, tipo, mes, apto_ids=None):
    """
    Busca os dados de todas as unidades consumidoras do prédio.
    :param cursor: Cursor do banco de dados.
    :param id_predio: ID do prédio.
    :param tipo: Tipo de conta ('agua' ou 'gas').
    :param mes: Mês no formato YYYY-MM.
    :param apto_ids: Lista opcional de IDs de apartamentos para filtrar.
    :return: Lista de dicionários com os dados das unidades.
    """
    query = """
        SELECT 
            a.nome_apto AS unidade,
            c.leitura_anterior,
            c.leitura_atual,
            c.consumo,
            ct.valor AS valor,
            ct.desconto AS desconto
        FROM consumos c
        JOIN consumo_tarifas ct ON c.id = ct.consumo_id
        JOIN apartamentos a ON a.id = c.apto_id
        WHERE a.predio_id = ? AND c.tipo = ? AND c.mes_ano = ?
    """
    params = [id_predio, tipo, mes]
    
    if apto_ids:
        placeholders = ','.join(['?'] * len(apto_ids))
        query += f" AND a.id IN ({placeholders})"
        params.extend(apto_ids)
    
    query += " ORDER BY a.nome_apto"
    
    cursor.execute(query, params)
    resultados = cursor.fetchall()

    unidades = []
    for unidade, leitura_anterior, leitura_atual, consumo, valor, desconto in resultados:
        unidades.append({
            "unidade": unidade,
            "leitura_anterior": leitura_anterior,
            "leitura_atual": leitura_atual,
            "consumo": consumo,
            "valor": valor,
            "desconto": desconto
        })

    return unidades

def gerar_relatorio_xls(unidades, titulos, dados_condominio, tarifas, desconto_tarifa_minima=None, preco_m3=None, tipo_relatorio=None, metodo_tarifario=None):
    """
    Gera um arquivo XLS com os dados das unidades consumidoras, informações do condomínio e tabela tarifária.
    :param unidades: Lista de dicionários com os dados das unidades.
    :param titulos: Lista de títulos das colunas.
    :param dados_condominio: Dicionário com informações do condomínio (nome, síndico, data).
    :param tarifas: Lista de dicionários com as faixas tarifárias (faixa e valor).
    :param desconto_tarifa_minima: Valor do desconto da tarifa mínima (opcional).
    :param preco_m3: Valor do m³ (opcional, para gás).
    :param tipo_relatorio: Tipo de relatório (ex.: "Consumo de Água" ou "Consumo de Gás").
    :param metodo_tarifario: Método tarifário vigente (ex.: "Tarifa Mínima" ou "Faixa Linear").
    :return: Buffer do arquivo XLS gerado.
    """
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet("Relatório Global")

    # Formatação
    bold = workbook.add_format({'bold': True})
    currency_format = workbook.add_format({'num_format': 'R$ #,##0.00'})
    title_format = workbook.add_format({'bold': True, 'font_size': 14})
    border_format = workbook.add_format({'border': 2})  # Formato com bordas
    border_currency_format = workbook.add_format({'border': 2, 'num_format': 'R$ #,##0.00'})  # Bordas + formato de moeda
    bold_border = workbook.add_format({'bold': True, 'border': 2})  # Formato negrito com bordas
    border_currency_format_bold = workbook.add_format({'bold': True, 'border': 2, 'num_format': 'R$ #,##0.00'})

    # Formato com bordas externas
    merged_border_format = workbook.add_format({'border': 2, 'align': 'center', 'valign': 'vcenter'})
    merged_border_format_bold = workbook.add_format({'bold': True, 'border': 2, 'align': 'center', 'valign': 'vcenter'})

    # Ajustar largura das colunas
    worksheet.set_column(0, 0, 12)  # Coluna "Unidade"
    worksheet.set_column(1, 2, 12)  # Colunas "Leitura Anterior" e "Leitura Atual"
    worksheet.set_column(3, 3, 12)  # Coluna "Consumo"
    worksheet.set_column(4, 4, 12)  # Coluna "Valor"
    worksheet.set_column(5, 5, 12)  # Coluna "Desconto"

    # Adicionar título
    row = 0
    worksheet.merge_range(row, 0, row, 5, f"Relatório Condominal de {tipo_relatorio}", title_format)
    row += 2

    # Adicionar informações do condomínio
    worksheet.write(row, 0, "Condomínio:", bold)
    worksheet.write(row, 2, dados_condominio.get("nome", ""))
    row += 1

    worksheet.write(row, 0, "Síndico:", bold)
    worksheet.write(row, 2, dados_condominio.get("sindico", ""))
    row += 1

    worksheet.write(row, 0, "Data:", bold)
    worksheet.write(row, 2, dados_condominio.get("data", ""))
    row += 2

    # Adicionar informações do relatório
    worksheet.write(row, 0, "Tipo de Relatório:", bold)
    worksheet.write(row, 2, tipo_relatorio)
    row += 1

    worksheet.write(row, 0, "Método Tarifário:", bold)
    worksheet.write(row, 2, metodo_tarifario)
    row += 1

    if desconto_tarifa_minima is not None:
        worksheet.write(row, 0, "Desconto Tarifa Mínima:", bold)
        worksheet.write(row, 2, desconto_tarifa_minima, currency_format)
        row += 1

    if preco_m3 is not None:
        worksheet.write(row, 0, "Valor do m³:", bold)
        worksheet.write(row, 2, preco_m3, currency_format)
        row += 1

    # Adicionar tabela tarifária
    row += 2
    worksheet.merge_range(row, 0, row, 2, "Tabela Tarifária da Concessionária", merged_border_format_bold)
    row += 1
    worksheet.write(row, 0, "Faixa", bold_border)
    worksheet.write(row, 1, "Valor Base", bold_border)
    worksheet.write(row, 2, "Valor do m³ adicional", bold_border)
    for tarifa in tarifas:
        row += 1
        worksheet.write(row, 0, f"{tarifa['faixa_inicio']} - {tarifa['faixa_fim']}", border_format)
        worksheet.write(row, 1, tarifa['valor_base'], border_currency_format)
        worksheet.write(row, 2, tarifa['valor_adicional'], border_currency_format)

    # --- Quadro de Informações de Consumo da Concessionária ---
    row += 2
    worksheet.merge_range(row, 0, row, 3, "Informações de Consumo da Concessionária", merged_border_format_bold)
    row += 1

    # Pegue os dados da fatura (pega o primeiro registro, que é o mês mais recente)
    fatura = dados_condominio.get("fatura_concessionaria", [])
    if fatura:
        fatura = fatura[0]  # (leitura_anterior, leitura_atual, volume_faturado, valor_total, volume_residual)
        labels = [
            ("Leitura Anterior", fatura[0]),
            ("Leitura Atual", fatura[1]),
            ("Volume Faturado m^3", fatura[2]),
            ("Volume Residual m^3", fatura[4]),
            ("Valor Total R$", fatura[3]),
        ]
        for label, valor in labels:
            worksheet.merge_range(row, 0, row, 2, label, merged_border_format_bold)
            worksheet.write(row, 3, valor, border_format)
            row += 1
    else:
        worksheet.merge_range(row, 0, row, 3, "Sem dados de fatura da concessionária", merged_border_format)

    # --- Quadro de Consumo Total dos Medidores Individuais ---
    row += 1
    worksheet.merge_range(row, 0, row, 2, "Consumo total dos medidores individuais", merged_border_format_bold)
    worksheet.write(row, 3, dados_condominio.get("consumo_total_unidades", ""), border_format)
    row += 2


    # Escrever os títulos das colunas
    for col, titulo in enumerate(titulos):
        worksheet.write(row, col, titulo, bold_border)

    # Escrever os dados das unidades
    consumo_total = 0.0
    valor_total = Decimal(0)
    desconto_total = Decimal(0)
    for unidade in unidades:
        row += 1
        worksheet.write(row, 0, unidade["unidade"], border_format)
        worksheet.write(row, 1, unidade["leitura_anterior"], border_format)
        worksheet.write(row, 2, unidade["leitura_atual"], border_format)
        worksheet.write(row, 3, unidade["consumo"], border_format)
        worksheet.write(row, 4, unidade["valor"], border_currency_format)
        worksheet.write(row, 5, unidade["desconto"], border_currency_format)

        # Somar os totais
        consumo_total += unidade["consumo"]
        valor_total += unidade["valor"]
        desconto_total += unidade["desconto"]

    # Adicionar linha de totais
    row += 1
    worksheet.write(row, 0, "Totais", bold_border)
    worksheet.write(row, 1, "", bold_border)
    worksheet.write(row, 2, "", bold_border)
    worksheet.write(row, 3, consumo_total, bold_border)
    worksheet.write(row, 4, valor_total, border_currency_format_bold)
    worksheet.write(row, 5, desconto_total, border_currency_format_bold)

    # Fechar o workbook
    workbook.close()
    output.seek(0)
    return output

# def gerar_relatorio_xls(unidades, titulos, desconto_tarifa_minima=None, preco_m3=None):
#     """
#     Gera um arquivo XLS com os dados das unidades consumidoras.
#     :param unidades: Lista de dicionários com os dados das unidades.
#     :param titulos: Lista de títulos das colunas.
#     :param desconto_tarifa_minima: Valor do desconto da tarifa mínima (opcional).
#     :param preco_m3: Valor do m³ (opcional, para gás).
#     :return: Buffer do arquivo XLS gerado.
#     """
#     output = io.BytesIO()
#     workbook = xlsxwriter.Workbook(output, {'in_memory': True})
#     worksheet = workbook.add_worksheet("Relatório Global")

#     # Formatação
#     bold = workbook.add_format({'bold': True})
#     currency_format = workbook.add_format({'num_format': 'R$ #,##0.00'})

#     # Adicionar informações adicionais no topo
#     row = 0
#     if desconto_tarifa_minima is not None:
#         worksheet.write(row, 0, "Desconto Tarifa Mínima:", bold)
#         worksheet.write(row, 1, desconto_tarifa_minima, currency_format)
#         row += 1

#     if preco_m3 is not None:
#         worksheet.write(row, 0, "Valor do m³:", bold)
#         worksheet.write(row, 1, preco_m3, currency_format)
#         row += 1

#     # Adicionar uma linha em branco antes da tabela
#     row += 1

#     # Escrever os títulos das colunas
#     for col, titulo in enumerate(titulos):
#         worksheet.write(row, col, titulo, bold)

#     # Escrever os dados das unidades
#     for unidade in unidades:
#         row += 1
#         worksheet.write(row, 0, unidade["unidade"])
#         worksheet.write(row, 1, unidade["leitura_anterior"])
#         worksheet.write(row, 2, unidade["leitura_atual"])
#         worksheet.write(row, 3, unidade["consumo"])
#         worksheet.write(row, 4, unidade["valor"], currency_format)
#         worksheet.write(row, 5, unidade["desconto"], currency_format)

#     # Fechar o workbook
#     workbook.close()
#     output.seek(0)
#     return output