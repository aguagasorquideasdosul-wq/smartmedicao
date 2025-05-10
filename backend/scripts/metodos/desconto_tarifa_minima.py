"""
📄 MÓDULO: desconto_tarifa_minima.py

🔹 Objetivo:
Aplica a tarifa oficial de consumo por faixa e distribui o excedente proporcionalmente a todas as unidades.
"""
import json 

def buscar_fatura(cursor, predio_id, tipo, mes):
    cursor.execute("""
        SELECT valor_total FROM contas_prediais
        WHERE predio_id = ? AND tipo = ? AND mes_ano = ?
    """, (predio_id, tipo, mes))
    row = cursor.fetchone()
    return row[0] if row else None

def buscar_tarifas(cursor, predio_id, tipo, mes):
    cursor.execute("""
        SELECT faixa_inicio, faixa_fim, preco, acumulado
        FROM tarifas
        WHERE predio_id = ? AND tipo = ?
          AND data_inicio <= ? AND (data_fim IS NULL OR data_fim >= ?)
        ORDER BY faixa_inicio
    """, (predio_id, tipo, f"{mes}-01", f"{mes}-01"))
    return cursor.fetchall()

def calcular_valor_tabelado(consumo, tarifas):
    for faixa in tarifas:
        inicio, fim, preco, acumulado = faixa
        if inicio <= consumo < fim:
            return round((consumo - inicio) * preco + acumulado, 2)
    return 0.0

def aplicar(cursor, predio_id, tipo, mes, parametros):
    tarifas = buscar_tarifas(cursor, predio_id, tipo, mes)
    if not tarifas:
        print(f"[ERRO] Nenhuma tarifa encontrada para {tipo}, mês {mes}.")
        return

    cursor.execute("""
        SELECT c.id, a.nome_apto, c.apto_id, c.consumo
        FROM consumos c
        JOIN apartamentos a ON a.id = c.apto_id
        WHERE c.tipo = ? AND c.mes_ano = ? AND a.predio_id = ?
    """, (tipo, mes, predio_id))
    consumos = cursor.fetchall()

    if not consumos:
        print(f"[ERRO] Nenhum consumo encontrado.")
        return

    valores_tabelados = []
    for consumo_id, nome_apto, apto_id, consumo in consumos:
        valor = calcular_valor_tabelado(consumo, tarifas)
        valores_tabelados.append((consumo_id, nome_apto, round(valor, 2)))

    # Somar os valores já arredondados para consistência
    total_tabelado = round(sum(v[2] for v in valores_tabelados), 2)
    fatura_total = buscar_fatura(cursor, predio_id, tipo, mes)

    if fatura_total is None:
        print(f"[ERRO] Fatura predial não encontrada.")
        return

    sobra = round(total_tabelado - fatura_total, 2)
    desconto_unitario = round(sobra / len(valores_tabelados), 2)

    print(f"[INFO] Total tabelado: R$ {total_tabelado:.2f}")
    print(f"[INFO] Valor fatura real: R$ {fatura_total:.2f}")
    print(f"[INFO] Sobra: R$ {sobra:.2f}")
    print(f"[INFO] Desconto unitário: R$ {desconto_unitario:.2f}")

    for consumo_id, nome_apto, valor in valores_tabelados:
        valor_final = round(valor - desconto_unitario, 2)
        detalhe_json = {
            "valor_tabelado": valor,
            "desconto": desconto_unitario,
            "valor_final": valor_final
        }

        # Converter o dicionário para uma string JSON
        detalhe_json_str = json.dumps(detalhe_json)

        # Inserir ou atualizar na tabela consumo_tarifas
        cursor.execute("""
            INSERT OR REPLACE INTO consumo_tarifas (consumo_id, metodo, valor, desconto, detalhe_json)
            VALUES (?, ?, ?, ?, ?)
        """, (consumo_id, "desconto_tarifa_minima", valor_final, desconto_unitario, detalhe_json_str))

        print(f"[OK] {nome_apto}: R$ {valor_final:.2f} (desconto: R$ {desconto_unitario:.2f})")
    # for consumo_id, nome_apto, valor in valores_tabelados:
    #     valor_final = round(valor - desconto_unitario, 2)
    #     cursor.execute("""
    #         UPDATE consumos
    #         SET valor = ?, desconto = ?, metodo_tarifario = ?
    #         WHERE id = ?
    #     """, (valor_final, desconto_unitario, "desconto_tarifa_minima", consumo_id))
    #     print(f"[OK] {nome_apto}: R$ {valor_final:.2f} (desconto: R$ {desconto_unitario:.2f})")
