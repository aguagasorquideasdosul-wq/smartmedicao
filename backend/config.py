# config.py
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv(override=True)

# Caminhos relativos com base no diretório atual do arquivo config.py
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Configuração do banco de dados
DATABASE_URL = os.environ.get('DATABASE_URL')
if DATABASE_URL:
    # Usar PostgreSQL se DATABASE_URL estiver definida
    DB_TYPE = 'postgresql'
    DB_PATH = DATABASE_URL
    print(f"Usando PostgreSQL: {DB_PATH}")
else:
    # Fallback para SQLite local
    print("⚠️ DATABASE_URL não definida. Usando SQLite local como fallback.")
    DB_TYPE = 'sqlite'
    DB_PATH = os.path.join(BASE_DIR, "db", "medidores.db")
    DB_TEST_PATH = os.path.join(BASE_DIR, "db", "test.db")

    # Se estiver rodando com TEST_MODE, usa test.db
    if os.environ.get("TEST_MODE") == "1":
        DB_PATH = DB_TEST_PATH

print(f"Configuração do banco de dados: {DB_TYPE} - {DB_PATH}")
# Configurações do Flask
SECRET_KEY = os.environ.get('SECRET_KEY', 'chave-padrao-desenvolvimento')
FLASK_ENV = os.environ.get('FLASK_ENV', 'development')

# Configurações do Cloudflare R2
R2_ACCESS_KEY_ID = os.environ.get('R2_ACCESS_KEY_ID')
R2_SECRET_ACCESS_KEY = os.environ.get('R2_SECRET_ACCESS_KEY')
R2_ACCOUNT_ID = os.environ.get('R2_ACCOUNT_ID')
R2_BUCKET_NAME = os.environ.get('R2_BUCKET_NAME', 'medidores-imagens')

# Configurações de email
SMTP_SERVER = os.environ.get('SMTP_SERVER')
SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
SMTP_USERNAME = os.environ.get('SMTP_USERNAME')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD')
