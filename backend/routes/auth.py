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


def _get_user_associations(cursor, user_id):
    cursor.execute("SELECT apartamento_id FROM usuario_apartamento WHERE usuario_id = ?", (user_id,))
    apto_ids = [row[0] for row in cursor.fetchall()]
    cursor.execute("SELECT predio_id FROM usuario_predio WHERE usuario_id = ?", (user_id,))
    predio_ids = [row[0] for row in cursor.fetchall()]
    return apto_ids, predio_ids


def _finalize_login(session, user_id, nome, email, role, cursor):
    apto_ids, predio_ids = _get_user_associations(cursor, user_id)
    session.clear()
    session['user_id'] = user_id
    session['user_name'] = nome
    session['user_email'] = email
    session['role'] = role
    session['apto_ids'] = apto_ids
    session['predio_ids'] = predio_ids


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
        "SELECT id, nome, senha_hash, role, ativo, redefinir_senha FROM usuarios WHERE LOWER(email) = ?",
        (email,)
    )
    row = cursor.fetchone()

    if not row:
        conn.close()
        return render_template('login.html', erro='Usuário não encontrado.')

    user_id, nome, senha_hash, role, ativo, redefinir_senha = row
    if not ativo:
        return render_template('login.html', erro='Conta desativada. Entre em contato com o administrador.')

    if not check_password_hash(senha_hash, senha):
        return render_template('login.html', erro='Credenciais inválidas.')

    if redefinir_senha:
        session.clear()
        session['reset_user_id'] = user_id
        session['reset_user_email'] = email
        return redirect(url_for('bp_auth.reset_password'))

    _finalize_login(session, user_id, nome, email, role, cursor)
    conn.close()
    return redirect(url_for('index'))


@bp_auth.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if 'reset_user_id' not in session:
        return redirect(url_for('bp_auth.login'))

    if request.method == 'GET':
        return render_template('reset_password.html')

    senha = request.form.get('senha', '')
    confirmar = request.form.get('confirmar', '')

    if not senha or not confirmar:
        return render_template('reset_password.html', erro='Preencha todos os campos.')
    if senha != confirmar:
        return render_template('reset_password.html', erro='As senhas não coincidem.')

    senha_hash = generate_password_hash(senha, method='pbkdf2:sha256', salt_length=16)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE usuarios SET senha_hash = ?, redefinir_senha = 0 WHERE id = ?",
        (senha_hash, session['reset_user_id'])
    )
    conn.commit()
    cursor.execute(
        "SELECT id, nome, email, role, ativo FROM usuarios WHERE id = ?",
        (session['reset_user_id'],)
    )
    row = cursor.fetchone()

    if not row:
        session.clear()
        conn.close()
        return redirect(url_for('bp_auth.login'))

    user_id, nome, email, role, ativo = row
    if not ativo:
        session.clear()
        conn.close()
        return render_template('login.html', erro='Conta desativada. Entre em contato com o administrador.')

    _finalize_login(session, user_id, nome, email, role, cursor)
    conn.close()
    return redirect(url_for('index'))


@bp_auth.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'GET':
        return render_template('forgot_password.html')

    email = request.form.get('email', '').strip().lower()
    if not email:
        return render_template('forgot_password.html', erro='Preencha o e-mail.')

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, ativo FROM usuarios WHERE LOWER(email) = ?", (email,))
    row = cursor.fetchone()
    if row and row[1]:
        cursor.execute("UPDATE usuarios SET redefinir_senha = 1 WHERE id = ?", (row[0],))
        conn.commit()
    conn.close()

    return render_template('forgot_password.html', mensagem='Se este e-mail estiver cadastrado, você receberá em breve instruções de redefinição.')


@bp_auth.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('bp_auth.login'))


@bp_auth.route('/register', methods=['GET', 'POST'])
@role_required(['admin'])
def register():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome FROM predios ORDER BY nome")
    predios = cursor.fetchall()
    cursor.execute(
        "SELECT a.id, a.nome_apto, p.id, p.nome FROM apartamentos a JOIN predios p ON a.predio_id = p.id ORDER BY p.nome, a.nome_apto"
    )
    apartamentos = cursor.fetchall()

    if request.method == 'GET':
        conn.close()
        return render_template('register.html', predios=predios, apartamentos=apartamentos, role='morador')

    email = request.form.get('email', '').strip().lower()
    nome = request.form.get('nome', '').strip()
    senha = request.form.get('senha', '')
    confirmar = request.form.get('confirmar', '')
    role = request.form.get('role', 'morador')
    predio_id = request.form.get('predio_id')
    apto_id = request.form.get('apto_id')

    if not email or not senha or not confirmar:
        conn.close()
        return render_template('register.html', erro='Preencha todos os campos.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos, selected_predio=predio_id, selected_apto=apto_id)

    if senha != confirmar:
        conn.close()
        return render_template('register.html', erro='As senhas não coincidem.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos, selected_predio=predio_id, selected_apto=apto_id)

    if role not in ('morador', 'admin_predio'):
        conn.close()
        return render_template('register.html', erro='Função inválida.', email=email, nome=nome, role='morador', predios=predios, apartamentos=apartamentos)

    cursor.execute("SELECT 1 FROM usuarios WHERE LOWER(email) = ?", (email,))
    if cursor.fetchone():
        conn.close()
        return render_template('register.html', erro='Já existe um usuário cadastrado com esse e-mail.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos, selected_predio=predio_id, selected_apto=apto_id)

    if role == 'morador':
        if not apto_id:
            conn.close()
            return render_template('register.html', erro='Selecione um apartamento.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos)
        try:
            apto_id = int(apto_id)
        except ValueError:
            conn.close()
            return render_template('register.html', erro='Apartamento inválido.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos)
        cursor.execute("SELECT id, nome_apto, predio_id FROM apartamentos WHERE id = ?", (apto_id,))
        apto = cursor.fetchone()
        if not apto:
            conn.close()
            return render_template('register.html', erro='Apartamento não encontrado.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos)
        _, nome_apto, predio_id = apto
        if not nome:
            nome = f"Morador {nome_apto}"
    elif role == 'admin_predio':
        if not predio_id:
            conn.close()
            return render_template('register.html', erro='Selecione um prédio.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos)
        try:
            predio_id = int(predio_id)
        except ValueError:
            conn.close()
            return render_template('register.html', erro='Prédio inválido.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos)
        cursor.execute("SELECT id, nome FROM predios WHERE id = ?", (predio_id,))
        predio = cursor.fetchone()
        if not predio:
            conn.close()
            return render_template('register.html', erro='Prédio não encontrado.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos)
        if not nome:
            nome = f"Síndico {predio[1]}"

    senha_hash = generate_password_hash(senha, method='pbkdf2:sha256', salt_length=16)
    try:
        cursor.execute(
            "INSERT INTO usuarios (email, nome, senha_hash, role) VALUES (?, ?, ?, ?)",
            (email, nome, senha_hash, role)
        )
        user_id = cursor.lastrowid

        if role == 'morador':
            cursor.execute(
                "INSERT OR IGNORE INTO usuario_apartamento (usuario_id, apartamento_id) VALUES (?, ?)",
                (user_id, apto_id)
            )
            cursor.execute(
                "INSERT OR IGNORE INTO usuario_predio (usuario_id, predio_id) VALUES (?, ?)",
                (user_id, predio_id)
            )
        elif role == 'admin_predio':
            cursor.execute(
                "INSERT OR IGNORE INTO usuario_predio (usuario_id, predio_id) VALUES (?, ?)",
                (user_id, predio_id)
            )

        conn.commit()
    except Exception:
        traceback.print_exc()
        conn.close()
        return render_template('register.html', erro='Erro ao criar usuário. Tente novamente.', email=email, nome=nome, role=role, predios=predios, apartamentos=apartamentos, selected_predio=predio_id, selected_apto=apto_id)

    conn.close()
    return render_template('login.html', mensagem='Usuário criado com sucesso. Faça login.')


@bp_auth.route('/users')
@role_required(['admin'])
def list_users():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, nome, role, ativo FROM usuarios ORDER BY nome")
    users = cursor.fetchall()
    user_data = []
    for user in users:
        user_id, email, nome, role, ativo = user
        cursor.execute("SELECT COUNT(*) FROM usuario_predio WHERE usuario_id = ?", (user_id,))
        predio_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM usuario_apartamento WHERE usuario_id = ?", (user_id,))
        apto_count = cursor.fetchone()[0]
        user_data.append((user_id, email, nome, role, ativo, predio_count, apto_count))
    conn.close()
    return render_template('listar_usuarios.html', users=user_data)


@bp_auth.route('/users/<int:user_id>/associations', methods=['GET', 'POST'])
@role_required(['admin'])
def manage_user_associations(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, nome, role, ativo FROM usuarios WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return redirect(url_for('bp_auth.list_users'))

    cursor.execute("SELECT predio_id, permission_level FROM usuario_predio WHERE usuario_id = ?", (user_id,))
    current_predios = []
    current_predio_permissions = {}
    for row in cursor.fetchall():
        current_predios.append(row[0])
        current_predio_permissions[row[0]] = row[1]
    cursor.execute("SELECT apartamento_id FROM usuario_apartamento WHERE usuario_id = ?", (user_id,))
    current_apartamentos = [row[0] for row in cursor.fetchall()]
    cursor.execute("SELECT id, nome FROM predios ORDER BY nome")
    predios = cursor.fetchall()
    cursor.execute(
        "SELECT a.id, a.nome_apto, p.id, p.nome FROM apartamentos a JOIN predios p ON a.predio_id = p.id ORDER BY p.nome, a.nome_apto"
    )
    apartamentos = cursor.fetchall()

    mensagem = None
    if request.method == 'POST':
        selected_predios = request.form.getlist('predio_id')
        selected_apartamentos = request.form.getlist('apto_id')

        predio_ids = []
        apto_ids = []
        for raw in selected_predios:
            try:
                predio_ids.append(int(raw))
            except ValueError:
                continue
        for raw in selected_apartamentos:
            try:
                apto_ids.append(int(raw))
            except ValueError:
                continue

        cursor.execute("DELETE FROM usuario_predio WHERE usuario_id = ?", (user_id,))
        cursor.execute("DELETE FROM usuario_apartamento WHERE usuario_id = ?", (user_id,))

        current_predio_permissions = {}
        if user[3] == 'admin':
            current_predios = []
            current_apartamentos = []
            mensagem = 'Administrador geral não precisa de associações.'
        elif user[3] == 'admin_predio':
            for predio_id in predio_ids:
                raw_perm = request.form.get(f'permission_level_{predio_id}', '1')
                try:
                    perm_level = int(raw_perm)
                except ValueError:
                    perm_level = 1
                cursor.execute(
                    "INSERT OR IGNORE INTO usuario_predio (usuario_id, predio_id, permission_level) VALUES (?, ?, ?)",
                    (user_id, predio_id, perm_level)
                )
                current_predio_permissions[predio_id] = perm_level
            current_predios = predio_ids
            current_apartamentos = []
            mensagem = 'Associações atualizadas com sucesso.'
        else:
            predio_ids_from_apartamentos = set()
            for apto_id in apto_ids:
                cursor.execute(
                    "INSERT OR IGNORE INTO usuario_apartamento (usuario_id, apartamento_id) VALUES (?, ?)",
                    (user_id, apto_id)
                )
                cursor.execute("SELECT predio_id FROM apartamentos WHERE id = ?", (apto_id,))
                row = cursor.fetchone()
                if row:
                    predio_ids_from_apartamentos.add(row[0])

            for predio_id in predio_ids:
                cursor.execute(
                    "INSERT OR IGNORE INTO usuario_predio (usuario_id, predio_id) VALUES (?, ?)",
                    (user_id, predio_id)
                )
            for predio_id in predio_ids_from_apartamentos:
                cursor.execute(
                    "INSERT OR IGNORE INTO usuario_predio (usuario_id, predio_id) VALUES (?, ?)",
                    (user_id, predio_id)
                )
            current_predios = list(set(predio_ids + list(predio_ids_from_apartamentos)))
            current_apartamentos = apto_ids
            mensagem = 'Associações atualizadas com sucesso.'

        conn.commit()

    conn.close()
    return render_template(
        'usuario_associacoes.html',
        user=user,
        predios=predios,
        apartamentos=apartamentos,
        current_predios=current_predios,
        current_apartamentos=current_apartamentos,
        current_predio_permissions=current_predio_permissions,
        mensagem=mensagem
    )
