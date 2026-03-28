import json
import sys
import os
import argparse

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from backend.scripts.importers.import_apartamentos import import_dados as import_apartamentos
from backend.scripts.importers.import_leituras import import_dados as import_leituras
from backend.scripts.importers.import_medidores import import_dados as import_medidores
from backend.scripts.importers.import_predio import importar_predio as import_predio
from backend.scripts.importers.import_tarifas import import_dados as import_tarifas
from backend.scripts.importers.import_metodos_prediais import import_dados as import_metodos_prediais
from backend.scripts.importers.import_contas import import_dados as import_contas
from backend.scripts.compute.calcular_consumos import calcular_consumos
from backend.scripts.compute.calcular_tarifas import calcular_tarifas

def carregar_projeto(json_path, force=False):
    """
    Carrega os dados de um projeto completo a partir de um JSON estruturado.
    """
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"O arquivo JSON '{json_path}' não foi encontrado.")

    # Obter o diretório base do arquivo JSON
    base_dir = os.path.dirname(json_path)

    with open(json_path, 'r', encoding='utf-8') as f:
        projeto = json.load(f)

    resultados = {}

    # Função auxiliar para resolver caminhos relativos
    def resolver_caminho(arquivo):
        return os.path.abspath(os.path.join(base_dir, arquivo))

    # 1 Importar dados do prédio
    if "predio" in projeto:
        caminho_predio = resolver_caminho(projeto["predio"])
        print(f"Importando dados do prédio: {caminho_predio}")
        resultados["predio"] = import_predio(caminho_predio, force)

    # 2 Importar dados dos apartamentos
    if "apartamentos" in projeto:
        caminho_apartamentos = resolver_caminho(projeto["apartamentos"])
        print(f"Importando dados dos apartamentos: {caminho_apartamentos}")
        resultados["apartamentos"] = import_apartamentos(caminho_apartamentos, force)

    # 3 Importar métodos tarifários
    if "metodos_tarifarios" in projeto:
        caminho_metodos = resolver_caminho(projeto["metodos_tarifarios"])
        print(f"Importando dados dos métodos tarifários: {caminho_metodos}")
        resultados["metodos_tarifarios"] = import_metodos_prediais(caminho_metodos)

    # 4 Importar dados dos medidores
    if "medidores" in projeto:
        resultados["medidores"] = []
        medidores = projeto["medidores"]
        if isinstance(medidores, list):  # Verificar se é uma lista
            for arquivo in medidores:
                caminho_medidor = resolver_caminho(arquivo)
                print(f"Importando dados dos medidores: {caminho_medidor}")
                resultado = import_medidores(caminho_medidor)
                resultados["medidores"].append(resultado)
        else:  # Caso seja um único arquivo
            caminho_medidor = resolver_caminho(medidores)
            print(f"Importando dados dos medidores: {caminho_medidor}")
            resultados["medidores"] = import_medidores(caminho_medidor)


    # 5 Importar dados das leituras
    if "leituras" in projeto:
        resultados["leituras"] = []
        leituras = projeto["leituras"]
        if isinstance(leituras, list):  # Verificar se é uma lista
            for arquivo in leituras:
                caminho_leitura = resolver_caminho(arquivo)
                print(f"Importando dados de leituras: {caminho_leitura}")
                resultado = import_leituras(caminho_leitura, force)
                resultados["leituras"].append(resultado)
        else:  # Caso seja um único arquivo
            caminho_leitura = resolver_caminho(leituras)
            print(f"Importando dados de leituras: {caminho_leitura}")
            resultados["leituras"] = import_leituras(caminho_leitura, force)

    # 6 Importar faixas tarifárias
    if "faixas_tarifarias" in projeto:
        resultados["faixas_tarifarias"] = []
        faixas_tarifarias = projeto["faixas_tarifarias"]
        if isinstance(faixas_tarifarias, list):  # Verificar se é uma lista
            for arquivo in faixas_tarifarias:
                caminho_faixa = resolver_caminho(arquivo)
                print(f"Importando dados de faixas tarifárias: {caminho_faixa}")
                resultado = import_tarifas(caminho_faixa)
                resultados["faixas_tarifarias"].append(resultado)
        else:  # Caso seja um único arquivo
            caminho_faixa = resolver_caminho(faixas_tarifarias)
            print(f"Importando dados de faixas tarifárias: {caminho_faixa}")
            resultados["faixas_tarifarias"] = import_tarifas(caminho_faixa)

    # 7 Importar contas prediais
    if "contas_prediais" in projeto:
        resultados["contas_prediais"] = []
        contas_prediais = projeto["contas_prediais"]
        if isinstance(contas_prediais, list):  # Verificar se é uma lista
            for arquivo in contas_prediais:
                caminho_conta = resolver_caminho(arquivo)
                print(f"Importando dados de contas prediais: {caminho_conta}")
                resultado = import_contas(caminho_conta)
                resultados["contas_prediais"].append(resultado)
        else:  # Caso seja um único arquivo
            caminho_conta = resolver_caminho(contas_prediais)
            print(f"Importando dados de contas prediais: {caminho_conta}")
            resultados["contas_prediais"] = import_contas(caminho_conta)

    if "consumos" in projeto:
        resultados["consumos"] = []
        consumos = projeto["consumos"]
        if isinstance(consumos, list):  # Verificar se é uma lista
            for consumo in consumos:
                if isinstance(consumo, dict):
                    mes_ano = consumo.get("mes_ano")
                    predio = consumo.get("predio")
                    tipo = consumo.get("tipo")
                    if mes_ano and predio and tipo:
                        print(f"Calculando consumo para: Mês={mes_ano}, Prédio={predio}, Tipo={tipo}")
                        try:
                            # Chamar a função calcular_consumos
                            resultado = calcular_consumos(mes_ano, predio, tipo)
                            resultados["consumos"].append({"status": "ok", "mensagem": resultado})
                            resultado = calcular_tarifas(mes_ano, predio, tipo)
                            resultados["consumos"].append({"status": "ok", "mensagem": resultado})
                        except Exception as e:
                            print(f"[ERRO] Falha ao calcular consumo para {consumo}: {e}")
                            resultados["consumos"].append({"status": "erro", "mensagem": str(e)})
                    else:
                        print(f"[ERRO] Dados incompletos para consumo: {consumo}")
                        resultados["consumos"].append({"status": "erro", "mensagem": f"Dados incompletos: {consumo}"})
                else:
                    print(f"[ERRO] Formato inválido para consumo: {consumo}")
                    resultados["consumos"].append({"status": "erro", "mensagem": f"Formato inválido: {consumo}"})       

    return resultados
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Importa os dados de um projeto completo a partir de um JSON estruturado.")
    parser.add_argument("json_path", help="Caminho para o arquivo JSON do projeto.")
    parser.add_argument("--force", action="store_true", help="Força a importação, sobrescrevendo dados duplicados.")
    args = parser.parse_args()

    try:
        resultados = carregar_projeto(args.json_path, args.force)

        # Exibir os resultados no console
        for categoria, resultado in resultados.items():
            print(f"\nResultados para {categoria}:")
            if isinstance(resultado, list):
                for res in resultado:
                    print(res)
            else:
                print(resultado)

    except Exception as e:
        print(f"Erro ao importar o projeto: {e}")