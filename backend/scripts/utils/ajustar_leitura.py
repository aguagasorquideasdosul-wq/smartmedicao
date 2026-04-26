import sqlite3
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))
from backend.config import DB_PATH

def ajustar_leitura(leitura_id, novo_medidor_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT id, medidor_id, data_leitura, valor FROM leituras WHERE id = ?", (leitura_id,))
    row = cursor.fetchone()

    if not row:
        print(f"[ERRO] Leitura com ID {leitura_id} não encontrada.")
        conn.close()
        return

    print(f"[INFO] Leitura original: ID={row[0]}, Medidor atual={row[1]}, Data={row[2]}, Valor={row[3]}")

    cursor.execute("SELECT id FROM medidores WHERE id = ?", (novo_medidor_id,))
    if not cursor.fetchone():
        print(f"[ERRO] Medidor com ID {novo_medidor_id} não encontrado.")
        conn.close()
        return

    cursor.execute("UPDATE leituras SET medidor_id = ? WHERE id = ?", (novo_medidor_id, leitura_id))
    conn.commit()
    conn.close()

    print(f"[OK] Leitura {leitura_id} atualizada para usar o medidor {novo_medidor_id}.")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Uso: python ajustar_leitura.py <leitura_id> <novo_medidor_id>")
    else:
        try:
            leitura_id = int(sys.argv[1])
            novo_medidor_id = int(sys.argv[2])
            ajustar_leitura(leitura_id, novo_medidor_id)
        except ValueError:
            print("[ERRO] Os argumentos devem ser números inteiros.")
