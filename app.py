from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'clinica_vida_plus_chave_segura'

DB_NAME = 'clinica_vida_novo.db'

# Credenciais da Administração Total (Topo da Hierarquia)
USUARIOS_AUTORIZADOS = {
    'nathally ferreira': {'nome_exibicao': 'Nathally Ferreira', 'senha': '0000'},
    'natyally ferreira': {'nome_exibicao': 'Nathally Ferreira', 'senha': '0000'},
    'nathally': {'nome_exibicao': 'Nathally Ferreira', 'senha': '0000'},
    'natyally': {'nome_exibicao': 'Nathally Ferreira', 'senha': '0000'}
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

def registrar_log(conn, responsavel, acao, detalhes):
    agora = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    conn.execute('''
        INSERT INTO logs_admin (responsavel, acao, detalhes, data_hora)
        VALUES (?, ?, ?, ?)
    ''', (responsavel, acao, detalhes, agora))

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
            data_cadastro TEXT
        )
    ''')

    colunas_necessarias = [
        ("telefone", "TEXT"),
        ("cpf", "TEXT"),
        ("risco_cirurgico", "TEXT DEFAULT 'Baixo'"),
        ("pendencia_exame", "TEXT DEFAULT 'Não'"),
        ("retorno_pendente", "TEXT DEFAULT 'Não'"),
        ("urgencia", "TEXT DEFAULT 'Não'"),
        ("samu_acionado", "TEXT DEFAULT 'Não'"),
        ("observacoes", "TEXT DEFAULT ''"),
        ("data_cadastro", "TEXT")
    ]
    for col, tipo in colunas_necessarias:
        try:
            conn.execute(f"ALTER TABLE pacientes ADD COLUMN {col} {tipo}")
        except sqlite3.OperationalError:
            pass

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

    conn.execute('''
        CREATE TABLE IF NOT EXISTS samu_chamados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            protocolo TEXT NOT NULL,
            paciente_nome TEXT NOT NULL,
            unidade_samu TEXT NOT NULL,
            gravidade TEXT NOT NULL,
            endereco_setor TEXT NOT NULL,
            ocorrencia TEXT NOT NULL,
            data_hora TEXT NOT NULL
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS funcionarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cargo TEXT NOT NULL,
            nivel_hierarquia INTEGER NOT NULL,
            registro_profissional TEXT,
            especialidade_setor TEXT,
            permissoes TEXT NOT NULL,
            status TEXT DEFAULT 'Ativo'
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS controle_ponto (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            funcionario_nome TEXT NOT NULL,
            cargo TEXT NOT NULL,
            tipo_registro TEXT NOT NULL,
            data_registro TEXT NOT NULL,
            hora_registro TEXT NOT NULL,
            observacao TEXT
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS logs_admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            responsavel TEXT NOT NULL,
            acao TEXT NOT NULL,
            detalhes TEXT NOT NULL,
            data_hora TEXT NOT NULL
        )
    ''')

    # Popula a hierarquia inicial com Nathally Ferreira no topo caso a tabela esteja vazia
    qtd_func = conn.execute('SELECT COUNT(*) FROM funcionarios').fetchone()[0]
    if qtd_func == 0:
        equipe_inicial = [
            ('Nathally Ferreira', 'Diretora Geral — Administração Total', 1, 'ADM-0001', 'Diretoria Executiva & Controle Total', 'Hierarquia Máxima: Controle Total do Sistema, Equipe, Ponto e Auditoria', 'Ativo'),
            ('Dr. Carlos Eduardo Mendes', 'Médico', 2, 'CRM-MG 54821', 'Cardiologia / Clínica Geral', 'Consultas, Prontuários, Laboratório e SAMU 192', 'Ativo'),
            ('Dra. Mariana Alves Rocha', 'Médica', 2, 'CRM-MG 61209', 'Pediatria / Urgência', 'Consultas, Prontuários, Laboratório e SAMU 192', 'Ativo'),
            ('Enf. Juliana Costa Lima', 'Enfermeira', 3, 'COREN-MG 412890', 'Triagem e Emergência SAMU', 'Cadastro, Laboratório, SAMU 192 e Ponto', 'Ativo'),
            ('Enf. Rafael Souza Pereira', 'Enfermeiro', 3, 'COREN-MG 498321', 'Enfermaria / Apoio Clínico', 'Cadastro, Laboratório e Ponto', 'Ativo')
        ]
        conn.executemany('''
            INSERT INTO funcionarios (nome, cargo, nivel_hierarquia, registro_profissional, especialidade_setor, permissoes, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', equipe_inicial)
        registrar_log(conn, 'Sistema', 'Inicialização Hierárquica', 'Nathally Ferreira definida como Diretora Geral (Nível 1 - Topo da Hierarquia).')

    conn.commit()
    conn.close()

init_db()

@app.context_processor
def inject_globals():
    conn = get_db()
    try:
        total = conn.execute('SELECT COUNT(*) FROM pacientes').fetchone()[0]
        pacientes_samu = conn.execute('SELECT id, nome, cpf FROM pacientes ORDER BY nome').fetchall()
        chamados_samu = conn.execute('SELECT * FROM samu_chamados ORDER BY id DESC LIMIT 10').fetchall()
    except Exception:
        total = 0
        pacientes_samu = []
        chamados_samu = []
    conn.close()
    return dict(
        total_pacientes_nav=total,
        autorizado_global=session.get('autorizado_acesso', False),
        pacientes_samu=pacientes_samu,
        chamados_samu=chamados_samu
    )

@app.route('/')
def index():
    return redirect(url_for('cadastro_paciente'))

# CENTRAL SAMU 192 — ACIONAMENTO COMPLETO
@app.route('/samu/acionar', methods=['POST'])
def acionar_samu():
    paciente_nome = request.form.get('paciente_nome', '').strip()
    unidade_samu = request.form.get('unidade_samu', 'USA — Unidade de Suporte Avançado (UTI Móvel)')
    gravidade = request.form.get('gravidade', 'Vermelho — Emergência Absoluta')
    endereco_setor = request.form.get('endereco_setor', 'Clínica Vida+ — Setor de Urgência').strip()
    ocorrencia = request.form.get('ocorrencia', '').strip()

    agora = datetime.now()
    protocolo = f"SAMU-{agora.strftime('%Y%m%d-%H%M%S')}"
    data_hora = agora.strftime('%d/%m/%Y %H:%M:%S')

    conn = get_db()
    conn.execute('''
        INSERT INTO samu_chamados (protocolo, paciente_nome, unidade_samu, gravidade, endereco_setor, ocorrencia, data_hora)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (protocolo, paciente_nome, unidade_samu, gravidade, endereco_setor, ocorrencia, data_hora))

    conn.execute("UPDATE pacientes SET samu_acionado = 'Sim', urgencia = 'Sim' WHERE nome = ?", (paciente_nome,))
    registrar_log(conn, session.get('usuario_logado', 'Plantão Clínico'), 'Acionamento SAMU 192', f"Protocolo {protocolo} | Paciente: {paciente_nome} | {unidade_samu} ({gravidade})")
    conn.commit()
    conn.close()

    flash(f"🚨 SAMU 192 ACIONADO! Protocolo: {protocolo} | Unidade: {unidade_samu} enviada para {endereco_setor}.", 'sucesso')
    return redirect(request.referrer or url_for('cadastro_paciente'))

# 1. CADASTRAR PACIENTE (SOMENTE INFORMAÇÕES PESSOAIS)
@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro_paciente():
    conn = get_db()
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        idade = request.form['idade'].strip()
        telefone = request.form.get('telefone', '').strip()
        cpf = request.form.get('cpf', '').strip()
        data_hoje = datetime.now().strftime('%Y-%m-%d')

        conn.execute('''
            INSERT INTO pacientes (
                nome, idade, telefone, cpf, risco_cirurgico,
                pendencia_exame, retorno_pendente, urgencia, samu_acionado,
                observacoes, data_cadastro
            )
            VALUES (?, ?, ?, ?, 'Baixo', 'Não', 'Não', 'Não', 'Não', '', ?)
        ''', (nome, idade, telefone, cpf, data_hoje))
        registrar_log(conn, session.get('usuario_logado', 'Recepção'), 'Cadastro de Paciente', f"Paciente cadastrado: {nome} (Idade: {idade})")
        conn.commit()
        conn.close()
        flash('Paciente cadastrado com sucesso!', 'sucesso')
        return redirect(url_for('cadastro_paciente'))

    conn.close()
    return render_template('cadastro.html', active_tab='cadastro')

# 2. MARCAÇÃO DE CONSULTAS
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
        registrar_log(conn, session.get('usuario_logado', 'Recepção'), 'Agendamento de Consulta', f"Especialidade: {especialidade} em {data_consulta} às {horario}")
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

# 3. FICHAS (ACESSO LIVRE E SOMENTE INFORMAÇÕES DO CADASTRO)
@app.route('/fichas', methods=['GET', 'POST'])
def fichas_historico():
    conn = get_db()
    if request.method == 'POST':
        paciente_id = request.form['paciente_id']
        nome = request.form['nome'].strip()
        idade = request.form['idade'].strip()
        telefone = request.form.get('telefone', '').strip()
        cpf = request.form.get('cpf', '').strip()

        conn.execute('''
            UPDATE pacientes 
            SET nome = ?, idade = ?, telefone = ?, cpf = ?
            WHERE id = ?
        ''', (nome, idade, telefone, cpf, paciente_id))
        registrar_log(conn, session.get('usuario_logado', 'Atendimento'), 'Atualização de Ficha Cadastral', f"Ficha #{paciente_id} atualizada: {nome}")
        conn.commit()
        flash('Informações cadastrais do paciente atualizadas!', 'sucesso')
        return redirect(url_for('fichas_historico'))

    busca = request.args.get('busca', '').strip()
    if busca:
        pacientes = conn.execute('''
            SELECT id, nome, idade, telefone, cpf FROM pacientes 
            WHERE nome LIKE ? OR cpf LIKE ? 
            ORDER BY id DESC
        ''', (f'%{busca}%', f'%{busca}%')).fetchall()
    else:
        pacientes = conn.execute('SELECT id, nome, idade, telefone, cpf FROM pacientes ORDER BY id DESC').fetchall()

    conn.close()
    return render_template('fichas.html', pacientes=pacientes, busca=busca, active_tab='fichas')

@app.route('/fichas/excluir/<int:paciente_id>', methods=['POST'])
def excluir_paciente(paciente_id):
    conn = get_db()
    paciente = conn.execute('SELECT nome FROM pacientes WHERE id = ?', (paciente_id,)).fetchone()
    nome_pac = paciente['nome'] if paciente else f"ID {paciente_id}"
    conn.execute('DELETE FROM consultas WHERE paciente_id = ?', (paciente_id,))
    conn.execute('DELETE FROM exames WHERE paciente_id = ?', (paciente_id,))
    conn.execute('DELETE FROM pacientes WHERE id = ?', (paciente_id,))
    registrar_log(conn, session.get('usuario_logado', 'Atendimento'), 'Exclusão de Ficha', f"Paciente removido: {nome_pac}")
    conn.commit()
    conn.close()
    flash('Ficha do paciente excluída com sucesso.', 'sucesso')
    return redirect(url_for('fichas_historico'))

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
        registrar_log(conn, session.get('usuario_logado', 'Laboratório'), 'Solicitação de Exame', f"Exame solicitado: {tipo_exame}")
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
    exame = conn.execute('SELECT paciente_id, tipo_exame FROM exames WHERE id = ?', (exame_id,)).fetchone()
    if exame:
        conn.execute("UPDATE exames SET status = 'Concluído', resultado = ? WHERE id = ?", (resultado, exame_id))
        pendentes = conn.execute("SELECT COUNT(*) FROM exames WHERE paciente_id = ? AND status = 'Pendente'", (exame['paciente_id'],)).fetchone()[0]
        if pendentes == 0:
            conn.execute("UPDATE pacientes SET pendencia_exame = 'Não' WHERE id = ?", (exame['paciente_id'],))
        registrar_log(conn, session.get('usuario_logado', 'Laboratório'), 'Laudo Liberado', f"{exame['tipo_exame']}: {resultado}")
        conn.commit()
        flash('Resultado laboratorial registrado!', 'sucesso')
    conn.close()
    return redirect(url_for('laboratorio'))

# ESTATÍSTICAS APRIMORADAS COM GRÁFICO LINEAR DUPLO E INDICADORES
@app.route('/estatisticas')
def estatisticas():
    conn = get_db()
    total_pacientes = conn.execute('SELECT COUNT(*) FROM pacientes').fetchone()[0]
    total_consultas = conn.execute('SELECT COUNT(*) FROM consultas').fetchone()[0]
    exames_pendentes = conn.execute("SELECT COUNT(*) FROM exames WHERE status = 'Pendente'").fetchone()[0]
    exames_concluidos = conn.execute("SELECT COUNT(*) FROM exames WHERE status = 'Concluído'").fetchone()[0]
    total_samu = conn.execute('SELECT COUNT(*) FROM samu_chamados').fetchone()[0]

    # Dados reais por data para o Gráfico Linear (Consultas x Pacientes)
    consultas_por_data = dict(conn.execute('''
        SELECT data_consulta, COUNT(*) as qtd 
        FROM consultas 
        WHERE data_consulta IS NOT NULL AND data_consulta != ''
        GROUP BY data_consulta
    ''').fetchall())

    pacientes_por_data = dict(conn.execute('''
        SELECT data_cadastro, COUNT(*) as qtd 
        FROM pacientes 
        WHERE data_cadastro IS NOT NULL AND data_cadastro != ''
        GROUP BY data_cadastro
    ''').fetchall())

    todas_datas = sorted(set(list(consultas_por_data.keys()) + list(pacientes_por_data.keys())))
    if not todas_datas:
        todas_datas = [datetime.now().strftime('%Y-%m-%d')]

    labels = []
    serie_consultas = []
    serie_pacientes = []
    for dt in todas_datas:
        try:
            partes = dt.split('-')
            labels.append(f"{partes[2]}/{partes[1]}")
        except Exception:
            labels.append(dt)
        serie_consultas.append(consultas_por_data.get(dt, 0))
        serie_pacientes.append(pacientes_por_data.get(dt, 0))

    # Ranking de Especialidades mais procuradas
    top_especialidades = conn.execute('''
        SELECT especialidade, COUNT(*) as total 
        FROM consultas 
        GROUP BY especialidade 
        ORDER BY total DESC 
        LIMIT 6
    ''').fetchall()

    # Status das Consultas
    status_consultas = conn.execute('''
        SELECT status, COUNT(*) as total 
        FROM consultas 
        GROUP BY status
    ''').fetchall()

    conn.close()

    return render_template(
        'estatisticas.html',
        total_pacientes=total_pacientes,
        total_consultas=total_consultas,
        exames_pendentes=exames_pendentes,
        exames_concluidos=exames_concluidos,
        total_samu=total_samu,
        labels=labels,
        serie_consultas=serie_consultas,
        serie_pacientes=serie_pacientes,
        top_especialidades=top_especialidades,
        status_consultas=status_consultas,
        active_tab='estatisticas'
    )

# 5. CONTROLE DE ACESSO — ADMINISTRAÇÃO TOTAL (NATHALLY FERREIRA), MÉDICOS, ENFERMEIROS E PONTO
@app.route('/controle-acesso', methods=['GET', 'POST'])
def controle_acesso():
    if request.method == 'POST':
        usuario_digitado = request.form.get('usuario', '').strip().lower()
        senha = request.form.get('senha', '').strip()

        if usuario_digitado in USUARIOS_AUTORIZADOS and USUARIOS_AUTORIZADOS[usuario_digitado]['senha'] == senha:
            nome_oficial = USUARIOS_AUTORIZADOS[usuario_digitado]['nome_exibicao']
            session['autorizado_acesso'] = True
            session['usuario_logado'] = nome_oficial
            conn = get_db()
            registrar_log(conn, nome_oficial, 'Acesso Administrativo Total', 'Login realizado no painel de Controle de Acesso e Hierarquia.')
            conn.commit()
            conn.close()
            flash(f"Bem-vinda, {nome_oficial}! Acesso de Administração Total (Topo da Hierarquia) liberado.", 'sucesso')
        else:
            flash('Nome ou senha inválidos. Apenas a Diretoria autorizada pode acessar.', 'erro')
        return redirect(url_for('controle_acesso'))

    autorizado = session.get('autorizado_acesso', False)
    funcionarios = []
    pontos = []
    logs = []
    total_medicos = 0
    total_enfermeiros = 0

    if autorizado:
        conn = get_db()
        funcionarios = conn.execute('SELECT * FROM funcionarios ORDER BY nivel_hierarquia ASC, nome ASC').fetchall()
        pontos = conn.execute('SELECT * FROM controle_ponto ORDER BY id DESC LIMIT 30').fetchall()
        logs = conn.execute('SELECT * FROM logs_admin ORDER BY id DESC LIMIT 40').fetchall()
        total_medicos = conn.execute("SELECT COUNT(*) FROM funcionarios WHERE cargo LIKE 'Médic%'").fetchone()[0]
        total_enfermeiros = conn.execute("SELECT COUNT(*) FROM funcionarios WHERE cargo LIKE 'Enfermeir%'").fetchone()[0]
        conn.close()

    return render_template(
        'controle_acesso.html',
        autorizado=autorizado,
        funcionarios=funcionarios,
        pontos=pontos,
        logs=logs,
        total_medicos=total_medicos,
        total_enfermeiros=total_enfermeiros,
        active_tab='acesso'
    )

@app.route('/controle-acesso/equipe', methods=['POST'])
def cadastrar_funcionario():
    if not session.get('autorizado_acesso'):
        return redirect(url_for('controle_acesso'))

    nome = request.form['nome'].strip()
    cargo = request.form['cargo']
    registro = request.form.get('registro_profissional', '').strip()
    setor = request.form.get('especialidade_setor', '').strip()

    if 'Médic' in cargo:
        nivel = 2
        permissoes = 'Consultas, Prontuários, Laboratório e SAMU 192'
    else:
        nivel = 3
        permissoes = 'Cadastro, Triagem, Laboratório e Ponto'

    conn = get_db()
    conn.execute('''
        INSERT INTO funcionarios (nome, cargo, nivel_hierarquia, registro_profissional, especialidade_setor, permissoes, status)
        VALUES (?, ?, ?, ?, ?, ?, 'Ativo')
    ''', (nome, cargo, nivel, registro, setor, permissoes))
    registrar_log(conn, session.get('usuario_logado', 'Nathally Ferreira'), 'Cadastro na Hierarquia', f"{cargo}: {nome} ({registro})")
    conn.commit()
    conn.close()

    flash(f"{cargo} {nome} adicionado(a) à hierarquia da Clínica Vida+!", 'sucesso')
    return redirect(url_for('controle_acesso'))

@app.route('/controle-acesso/ponto', methods=['POST'])
def registrar_ponto():
    if not session.get('autorizado_acesso'):
        return redirect(url_for('controle_acesso'))

    func_id = request.form['funcionario_id']
    tipo_registro = request.form['tipo_registro']
    observacao = request.form.get('observacao', '').strip()

    conn = get_db()
    func = conn.execute('SELECT nome, cargo FROM funcionarios WHERE id = ?', (func_id,)).fetchone()
    if func:
        agora = datetime.now()
        data_reg = agora.strftime('%d/%m/%Y')
        hora_reg = agora.strftime('%H:%M:%S')
        conn.execute('''
            INSERT INTO controle_ponto (funcionario_nome, cargo, tipo_registro, data_registro, hora_registro, observacao)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (func['nome'], func['cargo'], tipo_registro, data_reg, hora_reg, observacao))
        registrar_log(conn, session.get('usuario_logado', 'Nathally Ferreira'), 'Registro de Ponto', f"{func['nome']} ({func['cargo']}) — {tipo_registro} às {hora_reg}")
        conn.commit()
        flash(f"Ponto registrado: {func['nome']} — {tipo_registro} às {hora_reg}.", 'sucesso')
    conn.close()
    return redirect(url_for('controle_acesso'))

@app.route('/logout-acesso')
def logout_acesso():
    session.pop('autorizado_acesso', None)
    session.pop('usuario_logado', None)
    flash('Sessão administrativa encerrada com segurança.', 'sucesso')
    return redirect(url_for('controle_acesso'))

if __name__ == '__main__':
    app.run(debug=True)