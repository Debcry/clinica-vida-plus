import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "clinica_vida_plus_2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "clinica_vida_novo.db")

ESPECIALIDADES_MEDICAS = [
    "Clínica Geral",
    "Cardiologia",
    "Cirurgia Geral",
    "Dermatologia",
    "Endocrinologia",
    "Gastroenterologia",
    "Geriatria",
    "Ginecologia e Obstetrícia",
    "Medicina de Emergência / UTI",
    "Neurologia",
    "Oftalmologia",
    "Oncologia",
    "Ortopedia e Traumatologia",
    "Otorrinolaringologia",
    "Pediatria",
    "Pneumologia",
    "Psiquiatria",
    "Urologia",
]


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def tabela_existe(cursor, nome_tabela):
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (nome_tabela,),
    )
    return cursor.fetchone() is not None


def garantir_colunas(cursor, tabela, colunas_necessarias):
    cursor.execute(f"PRAGMA table_info({tabela})")
    existentes = {row["name"] for row in cursor.fetchall()}
    for coluna, definicao in colunas_necessarias.items():
        if coluna not in existentes:
            cursor.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {definicao}")
    return existentes


def inicializar_banco():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            idade INTEGER NOT NULL,
            telefone TEXT DEFAULT '',
            cpf TEXT DEFAULT '',
            especialidade TEXT DEFAULT 'Clínica Geral',
            status_consulta TEXT DEFAULT 'Inativa',
            pendencia_exame TEXT DEFAULT 'Não',
            retorno_pendente TEXT DEFAULT 'Não',
            urgencia TEXT DEFAULT 'Não',
            samu TEXT DEFAULT 'Não',
            risco_cirurgico TEXT DEFAULT 'Baixo',
            evolucao TEXT DEFAULT 'Paciente estável em acompanhamento.',
            data_cadastro TEXT DEFAULT ''
        )
    """)

    garantir_colunas(cursor, "pacientes", {
        "telefone": "TEXT DEFAULT ''",
        "cpf": "TEXT DEFAULT ''",
        "especialidade": "TEXT DEFAULT 'Clínica Geral'",
        "status_consulta": "TEXT DEFAULT 'Inativa'",
        "pendencia_exame": "TEXT DEFAULT 'Não'",
        "retorno_pendente": "TEXT DEFAULT 'Não'",
        "urgencia": "TEXT DEFAULT 'Não'",
        "samu": "TEXT DEFAULT 'Não'",
        "risco_cirurgico": "TEXT DEFAULT 'Baixo'",
        "evolucao": "TEXT DEFAULT 'Paciente estável em acompanhamento.'",
        "data_cadastro": "TEXT DEFAULT ''",
    })

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS exames_lab (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER,
            paciente_nome TEXT NOT NULL,
            tipo_exame TEXT NOT NULL,
            status TEXT DEFAULT 'Pendente',
            resultado TEXT DEFAULT 'Aguardando análise',
            data_solicitacao TEXT DEFAULT ''
        )
    """)

    conn.commit()
    conn.close()


def gerar_tabela_verdade():
    tabela = []
    for a in [False, True]:          # A = Agendamento
        for b in [False, True]:      # B = Documentos OK
            for c in [False, True]:  # C = Médico Disponível
                for d in [False, True]:  # D = Pagamento em Dia
                    normal_ok = a and b and c and d
                    emergencia_ok = c and (b or d)
                    tabela.append({
                        "A": "V" if a else "F",
                        "B": "V" if b else "F",
                        "C": "V" if c else "F",
                        "D": "V" if d else "F",
                        "normal": "LIBERADO" if normal_ok else "NEGADO",
                        "emergencia": "LIBERADO" if emergencia_ok else "NEGADO",
                    })
    return tabela


def calcular_estatisticas(pacientes, exames):
    total = len(pacientes)
    exames_lab_pendentes = sum(
        1 for e in exames if str(e.get("status", "")).strip().lower() == "pendente"
    )

    if total == 0:
        return {
            "total_pacientes": 0,
            "consultas_ativas": 0,
            "exames_lab_pendentes": exames_lab_pendentes,
            "idade_media": "0.0 anos",
            "pendencia_exame": 0,
            "retorno_pendente": 0,
            "urgencia_emergencia": 0,
            "samu_acionado": 0,
            "mais_novo_velho": "0a / 0a",
            "nomes_extremos": "Nenhum registro",
        }

    idades = [int(p["idade"]) for p in pacientes if p.get("idade") is not None]
    media = sum(idades) / len(idades) if idades else 0.0

    mais_novo = min(pacientes, key=lambda p: int(p.get("idade") or 0))
    mais_velho = max(pacientes, key=lambda p: int(p.get("idade") or 0))

    def eh_sim(valor):
        return str(valor or "").strip().lower() in ("sim", "1", "true", "s", "ativa")

    consultas_ativas = sum(
        1 for p in pacientes
        if str(p.get("status_consulta") or "").strip().lower() in ("ativa", "agendada", "sim", "1")
    )
    pendencia_exame = sum(1 for p in pacientes if eh_sim(p.get("pendencia_exame")))
    retorno_pendente = sum(1 for p in pacientes if eh_sim(p.get("retorno_pendente")))
    urgencia_emergencia = sum(1 for p in pacientes if eh_sim(p.get("urgencia")))
    samu_acionado = sum(1 for p in pacientes if eh_sim(p.get("samu")))

    return {
        "total_pacientes": total,
        "consultas_ativas": consultas_ativas,
        "exames_lab_pendentes": exames_lab_pendentes,
        "idade_media": f"{media:.1f} anos",
        "pendencia_exame": pendencia_exame,
        "retorno_pendente": retorno_pendente,
        "urgencia_emergencia": urgencia_emergencia,
        "samu_acionado": samu_acionado,
        "mais_novo_velho": f"{mais_novo['idade']}a / {mais_velho['idade']}a",
        "nomes_extremos": f"{mais_novo['nome']} | {mais_velho['nome']}",
    }


@app.route("/", methods=["GET"])
def index():
    inicializar_banco()
    conn = get_db_connection()
    pacientes = [dict(row) for row in conn.execute("SELECT * FROM pacientes ORDER BY id ASC").fetchall()]
    exames = [dict(row) for row in conn.execute("SELECT * FROM exames_lab ORDER BY id DESC").fetchall()]
    conn.close()

    stats = calcular_estatisticas(pacientes, exames)
    aba_ativa = request.args.get("aba", "estatisticas")

    return render_template(
        "index.html",
        stats=stats,
        pacientes=pacientes,
        exames=exames,
        especialidades=ESPECIALIDADES_MEDICAS,
        tabela_verdade=gerar_tabela_verdade(),
        resultado_acesso=None,
        aba_ativa=aba_ativa,
    )


@app.route("/cadastrar_paciente", methods=["POST"])
def cadastrar_paciente():
    nome = request.form.get("nome", "").strip()
    idade = request.form.get("idade", 0, type=int)
    telefone = request.form.get("telefone", "").strip()
    cpf = request.form.get("cpf", "").strip()
    especialidade = request.form.get("especialidade", "Clínica Geral")
    status_consulta = request.form.get("status_consulta", "Ativa")
    pendencia_exame = request.form.get("pendencia_exame", "Não")
    retorno_pendente = request.form.get("retorno_pendente", "Não")
    urgencia = request.form.get("urgencia", "Não")
    samu = request.form.get("samu", "Não")
    risco_cirurgico = request.form.get("risco_cirurgico", "Baixo")
    evolucao = request.form.get("evolucao", "").strip() or "Cadastro inicial realizado."
    data_cadastro = datetime.now().strftime("%Y-%m-%d %H:%M")

    if not nome or idade <= 0:
        flash("Informe um nome válido e uma idade maior que zero.", "erro")
        return redirect(url_for("index", aba="cadastrar"))

    conn = get_db_connection()
    conn.execute("""
        INSERT INTO pacientes (
            nome, idade, telefone, cpf, especialidade, status_consulta,
            pendencia_exame, retorno_pendente, urgencia, samu, risco_cirurgico,
            evolucao, data_cadastro
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        nome, idade, telefone, cpf, especialidade, status_consulta,
        pendencia_exame, retorno_pendente, urgencia, samu, risco_cirurgico,
        evolucao, data_cadastro
    ))
    conn.commit()
    conn.close()

    flash(f"Paciente {nome} cadastrado com sucesso!", "sucesso")
    return redirect(url_for("index", aba="estatisticas"))


@app.route("/atualizar_consulta", methods=["POST"])
def atualizar_consulta():
    paciente_id = request.form.get("paciente_id", type=int)
    especialidade = request.form.get("especialidade", "Clínica Geral")
    status_consulta = request.form.get("status_consulta", "Ativa")
    risco_cirurgico = request.form.get("risco_cirurgico", "Baixo")
    urgencia = request.form.get("urgencia", "Não")
    samu = request.form.get("samu", "Não")
    pendencia_exame = request.form.get("pendencia_exame", "Não")
    retorno_pendente = request.form.get("retorno_pendente", "Não")
    nova_evolucao = request.form.get("evolucao", "").strip()

    conn = get_db_connection()
    atual = conn.execute("SELECT evolucao FROM pacientes WHERE id = ?", (paciente_id,)).fetchone()
    historico_anterior = atual["evolucao"] if atual and atual["evolucao"] else ""

    if nova_evolucao:
        carimbo = datetime.now().strftime("%d/%m/%Y %H:%M")
        entrada = f"[{carimbo} - {especialidade}] {nova_evolucao}"
        evolucao_final = f"{entrada}\n\n{historico_anterior}".strip()
    else:
        evolucao_final = historico_anterior

    conn.execute("""
        UPDATE pacientes
        SET especialidade = ?, status_consulta = ?, risco_cirurgico = ?,
            urgencia = ?, samu = ?, pendencia_exame = ?, retorno_pendente = ?,
            evolucao = ?
        WHERE id = ?
    """, (
        especialidade, status_consulta, risco_cirurgico,
        urgencia, samu, pendencia_exame, retorno_pendente,
        evolucao_final, paciente_id
    ))
    conn.commit()
    conn.close()

    flash("Consulta e histórico clínico atualizados com sucesso!", "sucesso")
    return redirect(url_for("index", aba="fichas"))


@app.route("/acionar_samu", methods=["POST"])
def acionar_samu():
    paciente_id = request.form.get("paciente_id", type=int)
    tipo_ocorrencia = request.form.get("tipo_ocorrencia", "Emergência Clínica").strip()
    viatura = request.form.get("viatura", "USA - Unidade de Suporte Avançado (UTI Móvel)")
    observacao_samu = request.form.get("observacao_samu", "").strip()

    conn = get_db_connection()
    paciente = conn.execute("SELECT * FROM pacientes WHERE id = ?", (paciente_id,)).fetchone()

    if paciente:
        carimbo = datetime.now().strftime("%d/%m/%Y %H:%M")
        historico_anterior = paciente["evolucao"] or ""
        detalhe = f" — {observacao_samu}" if observacao_samu else ""
        registro_samu = (
            f"[🚑 SAMU 192 ACIONADO - {carimbo}] Ocorrência: {tipo_ocorrencia} | "
            f"Viatura despachada: {viatura}{detalhe}. Paciente sinalizado em Urgência/Emergência."
        )
        evolucao_final = f"{registro_samu}\n\n{historico_anterior}".strip()

        conn.execute("""
            UPDATE pacientes
            SET samu = 'Sim',
                urgencia = 'Sim',
                status_consulta = 'Ativa',
                risco_cirurgico = 'Alto',
                evolucao = ?
            WHERE id = ?
        """, (evolucao_final, paciente_id))
        conn.commit()
        flash(f"🚑 SAMU 192 acionado para {paciente['nome']} ({viatura})!", "samu")

    conn.close()
    return redirect(url_for("index", aba="fichas"))


@app.route("/alternar_campo/<int:paciente_id>/<campo>", methods=["POST"])
def alternar_campo(paciente_id, campo):
    campos_permitidos = {"samu", "urgencia", "pendencia_exame", "retorno_pendente", "status_consulta"}
    if campo not in campos_permitidos:
        return redirect(url_for("index", aba="fichas"))

    conn = get_db_connection()
    row = conn.execute(f"SELECT {campo} FROM pacientes WHERE id = ?", (paciente_id,)).fetchone()
    if row:
        valor_atual = str(row[campo] or "").strip()
        if campo == "status_consulta":
            novo_valor = "Concluída" if valor_atual == "Ativa" else "Ativa"
        else:
            novo_valor = "Não" if valor_atual == "Sim" else "Sim"
        conn.execute(f"UPDATE pacientes SET {campo} = ? WHERE id = ?", (novo_valor, paciente_id))
        conn.commit()
    conn.close()
    return redirect(url_for("index", aba="fichas"))


@app.route("/excluir_paciente/<int:paciente_id>", methods=["POST"])
def excluir_paciente(paciente_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM pacientes WHERE id = ?", (paciente_id,))
    conn.commit()
    conn.close()
    flash("Registro do paciente removido.", "sucesso")
    return redirect(url_for("index", aba="fichas"))


@app.route("/registrar_exame", methods=["POST"])
def registrar_exame():
    paciente_id = request.form.get("paciente_id", type=int)
    tipo_exame = request.form.get("tipo_exame", "").strip()
    data_solicitacao = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = get_db_connection()
    paciente = conn.execute("SELECT nome FROM pacientes WHERE id = ?", (paciente_id,)).fetchone()
    if paciente and tipo_exame:
        conn.execute("""
            INSERT INTO exames_lab (paciente_id, paciente_nome, tipo_exame, status, resultado, data_solicitacao)
            VALUES (?, ?, ?, 'Pendente', 'Aguardando análise', ?)
        """, (paciente_id, paciente["nome"], tipo_exame, data_solicitacao))
        conn.execute("UPDATE pacientes SET pendencia_exame = 'Sim' WHERE id = ?", (paciente_id,))
        conn.commit()
        flash(f"Exame '{tipo_exame}' solicitado para {paciente['nome']}.", "sucesso")
    conn.close()
    return redirect(url_for("index", aba="laboratorio"))


@app.route("/concluir_exame/<int:exame_id>", methods=["POST"])
def concluir_exame(exame_id):
    resultado = request.form.get("resultado", "").strip() or "Normal / Sem alterações"
    conn = get_db_connection()
    conn.execute("""
        UPDATE exames_lab
        SET status = 'Concluído', resultado = ?
        WHERE id = ?
    """, (resultado, exame_id))
    conn.commit()
    conn.close()
    flash("Resultado laboratorial registrado.", "sucesso")
    return redirect(url_for("index", aba="laboratorio"))


@app.route("/verificar_acesso", methods=["POST"])
def verificar_acesso():
    inicializar_banco()
    conn = get_db_connection()
    pacientes = [dict(row) for row in conn.execute("SELECT * FROM pacientes ORDER BY id ASC").fetchall()]
    exames = [dict(row) for row in conn.execute("SELECT * FROM exames_lab ORDER BY id DESC").fetchall()]
    conn.close()

    tipo = request.form.get("tipo_atendimento", "normal")
    a = request.form.get("agendamento") == "on"
    b = request.form.get("documentos") == "on"
    c = request.form.get("medico") == "on"
    d = request.form.get("pagamento") == "on"

    if tipo == "normal":
        liberado = a and b and c and d
        regra = "Consulta Normal: exige (A ∧ B ∧ C ∧ D)"
    else:
        liberado = c and (b or d)
        regra = "Emergência: exige C ∧ (B ∨ D)"

    resultado_acesso = {
        "liberado": liberado,
        "titulo": "ATENDIMENTO LIBERADO" if liberado else "ATENDIMENTO NEGADO",
        "regra": regra,
        "detalhes": f"Agendamento={'Sim' if a else 'Não'} | Documentos={'Sim' if b else 'Não'} | Médico={'Sim' if c else 'Não'} | Pagamento={'Sim' if d else 'Não'}",
    }

    return render_template(
        "index.html",
        stats=calcular_estatisticas(pacientes, exames),
        pacientes=pacientes,
        exames=exames,
        especialidades=ESPECIALIDADES_MEDICAS,
        tabela_verdade=gerar_tabela_verdade(),
        resultado_acesso=resultado_acesso,
        aba_ativa="acesso",
    )


if __name__ == "__main__":
    inicializar_banco()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)