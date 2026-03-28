from flask import Blueprint, request, session, redirect, url_for, render_template
import sqlite3
import traceback
from werkzeug.security import generate_password_hash, check_password_hash

from config import DB_PATH

bp_auth = Blueprint('bp_auth', __name__)

# suporte login: helpers de sessão e controle de acesso

def login_required(f):
    from functools import wraps

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('bp_auth.login'))
        return f(*args, **kwargs)

    return decorated_function


def role_required(roles):
    from functools import wraps

    def wrapper(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session or session['role'] not in roles:
                return redirect(url_for('bp_auth.login'))
            return f(*args, **kwargs)
        return decorated_function
    return wrapper


@bp_auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')

    email = request.form.get('email', '').strip().lower()
    senha = request.form.get('senha', '')

    if not email or not senha:
        return render_template('login.html', erro='Preencha e-mail e senha.')

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, senha_hash, role, apto_id, predio_id, ativo FROM usuarios WHERE LOWER(email) = ?",
        (email,)
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return render_template('login.html', erro='Usuário não encontrado.')

    user_id, nome, senha_hash, role, apto_id, predio_id, ativo = row
    if not ativo:
        return render_template('login.html', erro='Conta desativada. Entre em contato com o administrador.')

    if not check_password_hash(senha_hash, senha):
        return render_template('login.html', erro='Credenciais inválidas.')

    session.clear()
    session['user_id'] = user_id
    session['user_name'] = nome
    session['role'] = role
    session['apto_id'] = apto_id
    session['predio_id'] = predio_id

    return redirect(url_for('index'))


@bp_auth.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('bp_auth.login'))


@bp_auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')

    email = request.form.get('email', '').strip().lower()
    nome = request.form.get('nome', '').strip()
    senha = request.form.get('senha', '')
    confirmar = request.form.get('confirmar', '')
    role = request.form.get('role', 'morador')

    if not email or not senha or not confirmar:
        return render_template('register.html', erro='Preencha todos os campos.', email=email, nome=nome, role=role)

    if senha != confirmar:
        return render_template('register.html', erro='As senhas não coincidem.', email=email, nome=nome, role=role)

    if role not in ('morador', 'sindico'):
        return render_template('register.html', erro='Função inválida.', email=email, nome=nome, role='morador')

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT 1 FROM usuarios WHERE LOWER(email) = ?", (email,))
    if cursor.fetchone():
        conn.close()
        return render_template('register.html', erro='Já existe um usuário cadastrado com esse e-mail.', email=email, nome=nome, role=role)

    apto_id = None
    predio_id = None

    if role == 'morador':
        cursor.execute("SELECT id, nome_apto, predio_id FROM apartamentos WHERE LOWER(email) = ?", (email,))
        apto = cursor.fetchone()
        if not apto:
            conn.close()
            return render_template('register.html', erro='E-mail não encontrado em nenhum apartamento cadastrado.', email=email, nome=nome, role=role)
        apto_id, nome_apto, predio_id = apto
        if not nome:
            nome = f"Morador {nome_apto}"

    elif role == 'sindico':
        cursor.execute("SELECT id, nome FROM predios WHERE LOWER(email) = ?", (email,))
        predio = cursor.fetchone()
        if not predio:
            conn.close()
            return render_template('register.html', erro='E-mail não encontrado em nenhum prédio cadastrado.', email=email, nome=nome, role=role)
        predio_id, nome_predio = predio
        if not nome:
            nome = f"Síndico {nome_predio}"

    senha_hash = generate_password_hash(senha, method='pbkdf2:sha256', salt_length=16)
    try:
        cursor.execute(
            "INSERT INTO usuarios (email, nome, senha_hash, role, apto_id, predio_id) VALUES (?, ?, ?, ?, ?, ?)",
            (email, nome, senha_hash, role, apto_id, predio_id)
        )
        conn.commit()
    except Exception:
        traceback.print_exc()
        conn.close()
        return render_template('register.html', erro='Erro ao criar usuário. Tente novamente.', email=email, nome=nome, role=role)

    conn.close()
    return render_template('login.html', mensagem='Usuário criado com sucesso. Faça login.')
