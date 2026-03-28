"""
📄 MÓDULO: linear_faixa_unica.py

🔹 Objetivo:
Aplica uma tarifa linear para gás: divide o valor total da fatura pelo consumo total do prédio
para obter o valor por metro cúbico. Em seguida, aplica esse valor proporcionalmente a cada unidade.
"""
import json 

def buscar_fatura(cursor, predio_id, tipo, mes):
    cursor.execute("""
        SELECT valor_total FROM contas_prediais
        WHERE predio_id = ? AND tipo = ? AND mes_ano = ?
    """, (predio_id, tipo, mes))
    row = cursor.fetchone()
    return row[0] if row else None

def aplicar(cursor, predio_id, tipo, mes, parametros):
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

    consumo_total = sum([c[3] for c in consumos])
    if consumo_total == 0:
        print(f"[INFO] Consumo total igual a zero. Nenhuma tarifa será aplicada.")
        return

    fatura_total = buscar_fatura(cursor, predio_id, tipo, mes)
    if fatura_total is None:
        print(f"[ERRO] Fatura predial não encontrada.")
        return

    preco_unitario = round(fatura_total / consumo_total, 4)

    print(f"[INFO] Consumo total: {consumo_total:.2f} m³")
    print(f"[INFO] Valor da fatura: R$ {fatura_total:.2f}")
    print(f"[INFO] Valor do m³: R$ {preco_unitario:.4f}")

    for consumo_id, nome_apto, apto_id, consumo in consumos:
        valor = round(preco_unitario * consumo, 2)
        detalhe_json = json.dumps({
            "preco_unitario": preco_unitario,
            "valor_final": valor
        })
        cursor.execute("""
            INSERT OR REPLACE INTO consumo_tarifas (consumo_id, metodo, valor, desconto, detalhe_json)
            VALUES (?, ?, ?, ?, ?)
        """, (consumo_id, "linear_faixa_unica", valor, 0, detalhe_json))
        print(f"[OK] {nome_apto}: {consumo:.2f} m³ → R$ {valor:.2f}")
