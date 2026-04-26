# Teste manual do R2 - execute no terminal Python

import os
import sys
from datetime import datetime

# Adicionar backend ao path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.scripts.r2_storage import upload_to_r2, list_r2_objects

print("🧪 Testando Cloudflare R2...")

# Criar arquivo de teste
test_file = "temp/test_r2.txt"
os.makedirs("temp", exist_ok=True)

with open(test_file, 'w') as f:
    f.write("Teste R2 - " + str(datetime.now()))

try:
    # Upload
    object_key = "test/manual_test.txt"
    url = upload_to_r2(test_file, object_key)
    print(f"✅ Upload OK: {url}")

    # Listar
    objects = list_r2_objects("test/")
    print(f"📁 Objetos: {len(objects)}")

    print("🎉 R2 funcionando!")

except Exception as e:
    print(f"❌ Erro: {e}")
    print("Verifique as variáveis R2 no .env")

finally:
    if os.path.exists(test_file):
        os.remove(test_file)