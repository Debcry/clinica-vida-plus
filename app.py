from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'clinica_vida_plus_chave_segura'

DB_NAME = 'clinica_vida_novo.db'

USUARIOS_AUTORIZADOS = {
    'admin': 'vida123',
    'diretoria': 'admin2026'
}

ESPECIALIDADES = [
    "Clínica Geral", "Cardiologia", "Pediatria", "Ortopedia", "Ginecologia",
    "Dermatologia", "Neurologia", "Oftalmologia", "Psiquiatria", "Endocrinologia",
    "Gastroenterologia", "Urologia", "Otorrinolaringologia", "Pneumologia",
    "Nefrologia", "Reumatologia", "Oncologia", "Cirurgia Geral"
]

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            idade INTEGER NOT NULL,
            telefone TEXT,
            cpf TEXT,
            especialidade TEXT,
            status_consulta TEXT,
            risco_cirurgico TEXT,
            pendencia_exame TEXT,
            retorno_pendente TEXT,
            urgencia TEXT,
            samu_acionado TEXT,
            observacoes TEXT,
            data_cadastro TEXT DEFAULT CURRENT_DATE
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS consultas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER NOT NULL,
            especialidade TEXT NOT NULL,
            data_consulta TEXT NOT NULL,
            horario TEXT NOT NULL,
            status TEXT DEFAULT 'Agendada',
            observacoes TEXT,
            FOREIGN KEY (paciente_id) REFERENCES pacientes (id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS exames (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER NOT NULL,
            tipo_exame TEXT NOT NULL,
            data_solicitacao TEXT NOT NULL,
            status TEXT DEFAULT 'Pendente',
            resultado TEXT,
            FOREIGN KEY (paciente_id) REFERENCES pacientes (id)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Disponibiliza o contador de fichas em todas as páginas
@app.context_processor
def inject_globals():
    conn = get_db()
    try:
        total = conn.execute('SELECT COUNT(*) FROM pacientes').fetchone()[0]
    except Exception:
        total = 0
    conn.close()
    return dict(total_pacientes_nav=total)

@app.route('/')
def index():
    return redirect(url_for('cadastro_paciente'))

# 1. CADASTRAR PACIENTE (PÁGINA EXCLUSIVA)
@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro_paciente():
    conn = get_db()
    if request.method == 'POST':
        nome = request.form['nome']
        idade = request.form['idade']
        telefone = request.form.get('telefone', '')
        cpf = request.form.get('cpf', '')
        risco = request.form.get('risco_cirurgico', 'Baixo')
        urgencia = request.form.get('urgencia', 'Não')
        samu = request.form.get('samu_acionado', 'Não')
        obs = request.form.get('observacoes', '')
        data_hoje = datetime.now().strftime('%Y-%m-%d')

        conn.execute('''
            INSERT INTO pacientes (nome, idade, telefone, cpf, risco_cirurgico, pendencia_exame, retorno_pendente, urgencia, samu_acionado, observacoes, data_cadastro)
            VALUES (?, ?, ?, ?, ?, 'Não', 'Não', ?, ?, ?, ?)
        ''', (nome, idade, telefone, cpf, risco, urgencia, samu, obs, data_hoje))
        conn.commit()
        conn.close()
        flash('Paciente cadastrado com sucesso!', 'sucesso')
        return redirect(url_for('cadastro_paciente'))

    conn.close()
    return render_template('cadastro.html', active_tab='cadastro')

# 2. MARCAÇÃO DE CONSULTAS (PÁGINA EXCLUSIVA)
@app.route('/consultas', methods=['GET', 'POST'])
def marcar_consultas():
    conn = get_db()
    if request.method == 'POST':
        paciente_id = request.form['paciente_id']
        especialidade = request.form['especialidade']
        data_consulta = request.form['data_consulta']
        horario = request.form['horario']
        status = request.form.get('status', 'Agendada')
        obs = request.form.get('observacoes', '')

        conn.execute('''
            INSERT INTO consultas (paciente_id, especialidade, data_consulta, horario, status, observacoes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (paciente_id, especialidade, data_consulta, horario, status, obs))
        conn.commit()
        flash('Consulta agendada com sucesso!', 'sucesso')
        return redirect(url_for('marcar_consultas'))

    pacientes = conn.execute('SELECT id, nome, cpf FROM pacientes ORDER BY nome').fetchall()
    consultas = conn.execute('''
        SELECT c.*, p.nome as paciente_nome 
        FROM consultas c 
        JOIN pacientes p ON c.paciente_id = p.id 
        ORDER BY c.data_consulta DESC, c.horario ASC
    ''').fetchall()
    conn.close()
    return render_template('consultas.html', pacientes=pacientes, consultas=consultas, especialidades=ESPECIALIDADES, active_tab='consultas')

# 3. FICHAS & HISTÓRICO CLÍNICO
@app.route('/fichas', methods=['GET', 'POST'])
def fichas_historico():
    conn = get_db()
    if request.method == 'POST':
        paciente_id = request.form['paciente_id']
        nova_evolucao = request.form.get('nova_evolucao', '').strip()
        risco_cirurgico = request.form.get('risco_cirurgico')
        retorno_pendente = request.form.get('retorno_pendente')

        paciente = conn.execute('SELECT observacoes FROM pacientes WHERE id = ?', (paciente_id,)).fetchone()
        obs_atual = paciente['observacoes'] or ''

        if nova_evolucao:
            carimbo = datetime.now().strftime('%d/%m/%Y %H:%M')
            obs_atual = f"{obs_atual}\n[{carimbo}] {nova_evolucao}".strip()

        conn.execute('''
            UPDATE pacientes 
            SET observacoes = ?, risco_cirurgico = ?, retorno_pendente = ?
            WHERE id = ?
        ''', (obs_atual, risco_cirurgico, retorno_pendente, paciente_id))
        conn.commit()
        flash('Prontuário e evolução clínica atualizados!', 'sucesso')
        return redirect(url_for('fichas_historico'))

    busca = request.args.get('busca', '').strip()
    if busca:
        pacientes = conn.execute('''
            SELECT * FROM pacientes 
            WHERE nome LIKE ? OR cpf LIKE ? 
            ORDER BY id DESC
        ''', (f'%{busca}%', f'%{busca}%')).fetchall()
    else:
        pacientes = conn.execute('SELECT * FROM pacientes ORDER BY id DESC').fetchall()

    conn.close()
    return render_template('fichas.html', pacientes=pacientes, busca=busca, active_tab='fichas')

# 4. LABORATÓRIO
@app.route('/laboratorio', methods=['GET', 'POST'])
def laboratorio():
    conn = get_db()
    if request.method == 'POST':
        paciente_id = request.form['paciente_id']
        tipo_exame = request.form['tipo_exame']
        data_hoje = datetime.now().strftime('%d/%m/%Y')

        conn.execute('''
            INSERT INTO exames (paciente_id, tipo_exame, data_solicitacao, status, resultado)
            VALUES (?, ?, ?, 'Pendente', '')
        ''', (paciente_id, tipo_exame, data_hoje))

        conn.execute("UPDATE pacientes SET pendencia_exame = 'Sim' WHERE id = ?", (paciente_id,))
        conn.commit()
        flash('Exame laboratorial solicitado!', 'sucesso')
        return redirect(url_for('laboratorio'))

    pacientes = conn.execute('SELECT id, nome, cpf FROM pacientes ORDER BY nome').fetchall()
    exames = conn.execute('''
        SELECT e.*, p.nome as paciente_nome 
        FROM exames e 
        JOIN pacientes p ON e.paciente_id = p.id 
        ORDER BY e.id DESC
    ''').fetchall()
    conn.close()
    return render_template('laboratorio.html', pacientes=pacientes, exames=exames, active_tab='laboratorio')

@app.route('/laboratorio/concluir/<int:exame_id>', methods=['POST'])
def concluir_exame(exame_id):
    resultado = request.form.get('resultado', 'Normal / Sem alterações')
    conn = get_db()
    exame = conn.execute('SELECT paciente_id FROM exames WHERE id = ?', (exame_id,)).fetchone()
    if exame:
        conn.execute("UPDATE exames SET status = 'Concluído', resultado = ? WHERE id = ?", (resultado, exame_id))
        pendentes = conn.execute("SELECT COUNT(*) FROM exames WHERE paciente_id = ? AND status = 'Pendente'", (exame['paciente_id'],)).fetchone()[0]
        if pendentes == 0:
            conn.execute("UPDATE pacientes SET pendencia_exame = 'Não' WHERE id = ?", (exame['paciente_id'],))
        conn.commit()
        flash('Resultado laboratorial registrado!', 'sucesso')
    conn.close()
    return redirect(url_for('laboratorio'))

# ESTATÍSTICAS COM GRÁFICO LINEAR
@app.route('/estatisticas')
def estatisticas():
    conn = get_db()
    total_pacientes = conn.execute('SELECT COUNT(*) FROM pacientes').fetchone()[0]
    total_consultas = conn.execute('SELECT COUNT(*) FROM consultas').fetchone()[0]
    urgencias = conn.execute("SELECT COUNT(*) FROM pacientes WHERE urgencia = 'Sim'").fetchone()[0]
    exames_pendentes = conn.execute("SELECT COUNT(*) FROM exames WHERE status = 'Pendente'").fetchone()[0]

    dados_grafico = conn.execute('''
        SELECT data_consulta, COUNT(*) as qtd 
        FROM consultas 
        GROUP BY data_consulta 
        ORDER BY data_consulta ASC
    ''').fetchall()
    conn.close()

    labels = [row['data_consulta'] for row in dados_grafico] or ['25/11', '26/11', '27/11', '28/11']
    valores = [row['qtd'] for row in dados_grafico] or [2, 5, 3, 7]

    return render_template(
        'estatisticas.html',
        total_pacientes=total_pacientes,
        total_consultas=total_consultas,
        urgencias=urgencias,
        exames_pendentes=exames_pendentes,
        labels=labels,
        valores=valores,
        active_tab='estatisticas'
    )

# 5. CONTROLE DE ACESSO RESTRITO
@app.route('/controle-acesso', methods=['GET', 'POST'])
def controle_acesso():
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        senha = request.form.get('senha')
        if usuario in USUARIOS_AUTORIZADOS and USUARIOS_AUTORIZADOS[usuario] == senha:
            session['autorizado_acesso'] = True
            session['usuario_logado'] = usuario
            flash('Acesso autorizado!', 'sucesso')
        else:
            flash('Usuário ou senha inválidos. Acesso negado.', 'erro')
        return redirect(url_for('controle_acesso'))

    autorizado = session.get('autorizado_acesso', False)
    return render_template('controle_acesso.html', autorizado=autorizado, active_tab='acesso')

@app.route('/logout-acesso')
def logout_acesso():
    session.pop('autorizado_acesso', None)
    session.pop('usuario_logado', None)
    return redirect(url_for('controle_acesso'))

if __name__ == '__main__':
    app.run(debug=True)