#!/usr/bin/env python3
"""
Script de teste para upload de imagens no Cloudflare R2
"""
import os
import sys
from datetime import datetime

# Adicionar backend ao path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.scripts.r2_storage import upload_to_r2, list_r2_objects

def test_r2_upload():
    """Testa upload de arquivo para R2"""
    print("🧪 Testando upload para Cloudflare R2...")

    # Criar arquivo de teste
    test_file = "temp/test_image.txt"
    os.makedirs("temp", exist_ok=True)

    with open(test_file, 'w') as f:
        f.write("Arquivo de teste para R2\nData: " + str(datetime.now()))

    try:
        # Upload
        object_key = "test/test_file.txt"
        url = upload_to_r2(test_file, object_key)
        print(f"✅ Upload realizado: {url}")

        # Listar objetos
        objects = list_r2_objects("test/")
        print(f"📁 Objetos encontrados: {len(objects)}")

        for obj in objects:
            print(f"  - {obj['Key']} ({obj['Size']} bytes)")

        return True

    except Exception as e:
        print(f"❌ Erro no teste: {e}")
        return False

    finally:
        # Limpar arquivo de teste
        if os.path.exists(test_file):
            os.remove(test_file)

if __name__ == "__main__":
    success = test_r2_upload()
    sys.exit(0 if success else 1)