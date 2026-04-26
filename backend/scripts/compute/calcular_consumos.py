import sqlite3
import argparse
from datetime import datetime
import os
import sys
import math
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
from backend.config import DB_PATH

from decimal import Decimal, ROUND_HALF_UP

def truncar(valor, casas_decimais):
    """
    Trunca um número decimal para o número especificado de casas decimais.
    """
    print(f"[DEBUG] Truncando valor: {valor} para {casas_decimais} casas decimais.")
    fator = 10 ** casas_decimais
    return math.trunc(valor * fator) / fator

def calcular_consumos(mes, nome_predio=None, tipo_especifico=None, override=False):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    filtro_predio = ""
    params = []

    if nome_predio:
        filtro_predio = "AND UPPER(p.nome) = UPPER(?)"
        params.append(nome_predio)

    if tipo_especifico:
        #filtro_predio += " AND m.tipo = ?"
        params.append(tipo_especifico)

    cursor.execute(f"""
        SELECT a.id, a.nome_apto, p.nome, m.tipo
        FROM apartamentos a
        JOIN predios p ON p.id = a.predio_id
        JOIN medidores m ON m.apto_id = a.id
        WHERE 1=1
        {filtro_predio}
        AND m.tipo = ?
        GROUP BY a.id, m.tipo
    """, params)


    apto_tipos = cursor.fetchall()

    print(f"[INFO] Encontrados {len(apto_tipos)} apartamentos com medidores do tipo {tipo_especifico}.")    
    #print(f"[INFO] Processando consumos para o mês: {apto_tipos}.")

    # Verificar se já existem consumos calculados para todos os apartamentos
    if not override:
        cursor.execute(f"""
            SELECT COUNT(*)
            FROM consumos c
            JOIN apartamentos a ON c.apto_id = a.id
            JOIN predios p ON a.predio_id = p.id
            WHERE c.mes_ano = ?
            {filtro_predio}
            AND c.tipo = ?
        """, [mes] + params )
        consumos_existentes = cursor.fetchone()[0]

        if consumos_existentes > 0:
            conn.close()
            print(f"[ALERTA] Já existem consumos calculados para {consumos_existentes} apartamentos no período {mes}.")
            print(f"[ALERTA] Use --override=True para sobrescrever.")
            return {
                "status": "existe",
                "mensagem": f"Já existem consumos calculados para {consumos_existentes} apartamentos no período {mes}. Use override=True para sobrescrever."
            }
            

    for apto_id, nome_apto, nome_predio, tipo in apto_tipos:
        cursor.execute("""
            SELECT l.medidor_id, l.data_leitura, l.valor,
                   m.data_remocao, m.leitura_final, m.leitura_inicial
            FROM leituras l
            JOIN medidores m ON m.id = l.medidor_id
            WHERE m.apto_id = ? AND m.tipo = ?
            ORDER BY l.data_leitura
        """, (apto_id, tipo))

        leituras = cursor.fetchall()
        if len(leituras) < 2:
            print(f"[INFO] Não há leituras suficientes para o apartamento {nome_apto} ({tipo}).")
            continue

        entradas = [{
            "medidor_id": row[0],
            "data": row[1],
            "valor": row[2],
            "remocao": row[3],
            "leitura_final": row[4],
            "leitura_inicial": row[5]
        } for row in leituras]

        debug = True#False
        # if nome_apto.startswith("10"):
        #     print(f"[DEBUG] Processando apartamento {nome_apto} (ID: {apto_id}, Tipo: {tipo})")
        #     print(f"[DEBUG] Leituras: {leituras}")
        #     debug = True

        for i in range(1, len(entradas)):
            anterior = entradas[i - 1]
            atual = entradas[i]
            if atual["data"][:7] != mes:
                continue

            consumo_total = Decimal('0')
            troca_detectada = False

            if anterior["medidor_id"] == atual["medidor_id"]:
                consumo_total = Decimal(str(atual["valor"])) - Decimal(str(anterior["valor"]))
                #print(f"[INFO] Medidor não trocado: {atual["valor"]} - {anterior["valor"]}")
            else:
                d1 = Decimal(str(anterior["leitura_final"] or anterior["valor"])) - Decimal(str(anterior["valor"]))
                d2 = Decimal(str(atual["valor"])) - Decimal(str(atual["leitura_inicial"] or '0'))
                consumo_total = d1 + d2
                troca_detectada = True

            if consumo_total <  Decimal('-0.1'):
                print(f"[ALERTA] Consumo NEGATIVO ignorado: {round(consumo_total, 2)} m³ - Apto: {nome_apto}, Prédio: {nome_predio}, Tipo: {tipo}")
                continue
            elif Decimal('-0.1') <= consumo_total < Decimal('0'):
                print(f"[INFO] Consumo muito pequeno ajustado de {round(consumo_total, 2)} para 0 - Apto: {nome_apto}, Prédio: {nome_predio}, Tipo: {tipo}")
                consumo_total = Decimal('0')

            # Arredondar o consumo total para 2 casas decimais
            consumo_total = consumo_total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if debug:
                print(f"[DEBUG] Leitura anterior: {anterior['valor']} em {anterior['data']}")
                print(f"[DEBUG] Leitura atual: {atual['valor']} em {atual['data']}")
                print(f"[DEBUG] Consumo calculado: {consumo_total}")

            cursor.execute("""
                SELECT COUNT(*) FROM consumos
                WHERE apto_id = ? AND tipo = ? AND mes_ano = ?
            """, (apto_id, tipo, mes))
            row = cursor.fetchone()

            obs = None
            if troca_detectada:                
                obs = (
                    f"Troca de medidor detectada entre leituras:\n"
                    f"  - Apartamento: {nome_apto}\n"
                    f"  - Tipo de medição: {tipo}\n"
                    f"  - Leitura anterior: {anterior['valor']} em {anterior['data']} (Medidor ID: {anterior['medidor_id']})\n"
                    f"  - Final do medidor anterior: {anterior['leitura_final']} (Remoção: {anterior['remocao']})\n"
                    f"  - Leitura atual: {atual['valor']} em {atual['data']} (Medidor ID: {atual['medidor_id']})\n"
                    f"  - Inicial do medidor atual: {atual['leitura_inicial']}"
                )

            l0 = anterior["valor"]
            l1 = atual["valor"]    
            if row[0] == 0:
                cursor.execute("""
                    INSERT INTO consumos (apto_id, tipo, mes_ano, leitura_anterior, leitura_atual, consumo, observacao)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (apto_id, tipo, mes, l0, l1, float(consumo_total), obs))
            elif override:
                cursor.execute("""
                    DELETE FROM consumos
                    WHERE apto_id = ? AND tipo = ? AND mes_ano = ?
                """, (apto_id, tipo, mes))
                cursor.execute("""
                    INSERT INTO consumos (apto_id, tipo, mes_ano, leitura_anterior, leitura_atual, consumo, observacao)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (apto_id, tipo, mes,  l0, l1, float(consumo_total), obs))

            #print("resultado:", apto_id, tipo, mes, round(consumo_total, 2))
            print(f"resultado: Apto {apto_id}, Tipo: {tipo}, Mês: {mes}, Consumo: {consumo_total} m³")
            if troca_detectada:
                print(f"[INFO] Troca de medidor detectada ENTRE leituras - Apto: {nome_apto}, Prédio: {nome_predio}, Tipo: {tipo}")
                print(f"  Leitura anterior: {anterior['valor']} em {anterior['data']} (medidor {anterior['medidor_id']})")
                print(f"  Final do medidor anterior: {anterior['leitura_final']} - Remoção: {anterior['remocao']}")
                print(f"  Leitura atual: {atual['valor']} em {atual['data']} (medidor {atual['medidor_id']})")
                print(f"  Inicial do medidor atual: {atual['leitura_inicial']}")
            break

    conn.commit()
    conn.close()
    print(f"Consumos calculados para {mes}" +
          (f", prédio: {nome_predio}" if nome_predio else "") +
          (f", tipo: {tipo_especifico}" if tipo_especifico else "") + ".")
    
    return {"status": "ok", "mensagem": "Consumos calculados com sucesso."}

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--override', action='store_true', help='Sobrescreve consumos existentes')
    parser.add_argument('--mes', required=True, help="Mês no formato YYYY-MM")
    parser.add_argument('--predio', help="Nome do prédio (opcional)")
    parser.add_argument('--tipo', help="Tipo de medidor: agua ou gas (opcional)")
    args = parser.parse_args()

    calcular_consumos(args.mes, args.predio, args.tipo, override=args.override)
