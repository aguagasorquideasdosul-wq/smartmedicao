from pathlib import Path
import re

files = [Path('app/app.py')] + sorted(Path('backend/routes').glob('*.py'))
for path in files:
    text = path.read_text(encoding='utf-8')
    if path.name == 'app.py':
        # Replace DB setup for app entrypoint
        text = re.sub(r'import sqlite3\n\n# Adiciona o caminho para o backend\n',
                      'import sys\nimport os\n\n# Ajusta o path para que import backend.* funcione quando rodar diretamente de app/app.py\nROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))\nsys.path.insert(0, ROOT_DIR)\n\n',
                      text)
        text = re.sub(r'from config import DB_PATH\nfrom database import criar_tabelas\n\n# Criação das tabelas no banco de dados\nconn = sqlite3.connect\(DB_PATH\)\ncriar_tabelas\(conn\)\nconn.close\(\)\n\n',
                      'from backend.config import DB_TYPE\nfrom backend.db import get_connection\nfrom backend.database import criar_tabelas\n\n# Criação das tabelas locais apenas quando estiver usando SQLite\nif DB_TYPE == "sqlite":\n    conn = get_connection()\n    criar_tabelas(conn)\n    conn.close()\n\n',
                      text)
        path.write_text(text, encoding='utf-8')
        print(f'Patched {path}')
    else:
        # Replace config sqlite pattern with DB abstraction
        text = re.sub(r'import sqlite3\s*\n\s*from config import DB_PATH', 'from backend.db import get_connection', text)
        text = re.sub(r'from config import DB_PATH\s*\n\s*import sqlite3', 'from backend.db import get_connection', text)
        text = re.sub(r'from config import DB_PATH', 'from backend.db import get_connection', text)
        text = re.sub(r'conn = sqlite3\.connect\(DB_PATH\)', 'conn = get_connection()', text)
        path.write_text(text, encoding='utf-8')
        print(f'Patched {path}')
