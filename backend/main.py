import os
from database_postgres import init_db
from app.app import app

if __name__ == '__main__':
    # Inicializar banco de dados
    init_db()
    print("Banco de dados inicializado com sucesso.")

    # Executar aplicação Flask
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
