import sys
import os
import sqlite3

# Adiciona o caminho para o backend
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../backend')))

from flask import Flask, render_template
from config import DB_PATH
from database import criar_tabelas

# Criação das tabelas no banco de dados
conn = sqlite3.connect(DB_PATH)
criar_tabelas(conn)
conn.close()

# Inicializa app Flask
app = Flask(__name__)
#login data
app.secret_key = os.environ.get('SECRET_KEY', 'trocar_por_valor_secreto')

# Importa e registra blueprints
from backend.routes.predios import bp_predios
from backend.routes.apartamentos import bp_apartamentos
from backend.routes.medidores import bp_medidores
from backend.routes.tarifa_consecionaria import bp_tarifas
from backend.routes.faturas import bp_faturas
from backend.routes.metodos import bp_metodos
from backend.routes.leituras import bp_leituras
from backend.routes.consumos import bp_consumos
from backend.routes.tarifas_unidades import bp_tarifas_unidades
from backend.routes.relatorios import bp_relatorios
#login data
from backend.routes.auth import bp_auth, login_required

app.register_blueprint(bp_predios)
app.register_blueprint(bp_apartamentos)
app.register_blueprint(bp_medidores)
app.register_blueprint(bp_tarifas)
app.register_blueprint(bp_faturas)
app.register_blueprint(bp_metodos)
app.register_blueprint(bp_leituras)
app.register_blueprint(bp_consumos)
app.register_blueprint(bp_tarifas_unidades)
app.register_blueprint(bp_relatorios)
#login data
app.register_blueprint(bp_auth)

# Rota principal
@app.route('/')
#login data
@login_required
def index():
    return render_template('index.html')

# Páginas HTML estáticas
@app.route('/cadastro/predio')
def pagina_cadastro_predio():
    return render_template('cadastro_predio.html')

@app.route('/listar/predios')
def pagina_listar_predios():
    return render_template('listar_predios.html')

@app.route('/listar/apartamentos')
def pagina_listar_apartamentos():
    return render_template('listar_apartamentos.html')

@app.route('/cadastro/apartamento')
def pagina_cadastro_apartamento():
    return render_template('cadastro_apartamento.html')

@app.route('/listar/medidores')
def pagina_listar_medidores():
    return render_template('listar_medidores.html')

@app.route('/cadastro/medidor')
def pagina_cadastro_medidor():
    return render_template('cadastro_medidor.html')

@app.route('/listar/tarifas_consecionaria')
def pagina_listar_tarifas_consecionaria():
    return render_template('listar_tarifas_consecionaria.html')

@app.route('/cadastro/tarifa_consecionaria')
def pagina_cadastro_tarifa_consecionaria():
    return render_template('cadastro_tarifa_consecionaria.html')

@app.route('/listar/faturas_prediais')
def pagina_listar_faturas_prediais():
    return render_template('listar_faturas_prediais.html')

@app.route('/cadastro/fatura_predial')
def pagina_cadastro_fatura_predial():
    return render_template('cadastro_fatura_predial.html')

@app.route('/listar/metodos_calculo')
def pagina_listar_metodos_calculo():
    return render_template('listar_metodos_calculo.html')

@app.route('/cadastro/metodo_calculo')
def pagina_cadastro_metodo_calculo():
    return render_template('cadastro_metodo_calculo.html')

@app.route('/listar/leituras')
def pagina_listar_leituras():
    return render_template('listar_leituras.html')

@app.route('/cadastro/leituras')
def pagina_cadastro_leituras():
    return render_template('cadastro_leituras.html')

@app.route('/listar/consumos')
def pagina_listar_consumos():
    return render_template('listar_consumos.html')

@app.route('/calculos/consumos')
def pagina_calculos_consumos():
    return render_template('calculo_consumos.html')

@app.route('/listar/tarifas_unidades')
def pagina_listar_tarifas_unidades():
    return render_template('listar_tarifas_unidades.html')

@app.route('/calculos/tarifas_unidades')
def pagina_calculos_tarifas_unidades():
    return render_template('calculo_tarifas_unidades.html')


@app.route('/calculos/relatorios')
def pagina_relatorios():
    return render_template('relatorios.html')

#login data begin
@app.route('/calculos/histogramas')
def pagina_histogramas():
    return render_template('histogramas.html')

@app.route('/calculos/historicos')
def pagina_historicos():
    return render_template('historicos.html')

@app.route('/calculos/aguaversusgas')
def pagina_aguaversusgas():
    return render_template('aguaversusgas.html')


@app.route('/calculos/desvios_consumo')
def pagina_mapaconsumo():
    return render_template('relatoriodesvios.html')
#login data end

# @app.route("/cadastro/apartamento")
# def pagina_cadastro_apartamento():
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("SELECT id, nome FROM predios ORDER BY nome")
#     predios = [dict(id=row[0], nome=row[1]) for row in cursor.fetchall()]
#     conn.close()
#     return render_template("cadastro_apartamento.html", predios=predios)

# @app.route('/apartamentos')
# def listar_apartamentos():
#     return render_template('listar_apartamentos.html')

if __name__ == '__main__':
    app.run(debug=True)
