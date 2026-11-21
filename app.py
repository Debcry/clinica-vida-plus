import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
DB_PATH = os.path.join(BASE_DIR, "clinica_vida_novo.db")

app = Flask(__name__, template_folder=TEMPLATE_DIR)
app.secret_key = "clinica_vida_mais_chave_secreta"

ESPECIALIDADES_MEDICAS = [
    "Clínica Geral",
    "Cardiologia",
    "Dermatologia",
    "Ginecologia",
    "Ortopedia",
    "Pediatria",
    "Psiquiatria",
    "Neurologia",
    "Endocrinologia",
    "Oftalmologia",
    "Cirurgia Geral",
]

RISCOS_CIRURGICOS = [
    "Não avaliado",
    "Baixo",
    "Moderado",
    "Alto",
]

EVOLUCOES_PACIENTE = [
    "Estável",
    "Melhora clínica",
    "Em observação",
    "Agravamento",
]

CLASSIFICACOES_ATENDIMENTO = [
    "Eletivo / Rotina",
    "Urgência",
    "Emergência",
]

EXAMES_LABORATORIAIS_PADRAO = [
    "Hemograma Completo",
    "Glicemia em Jejum e HbA1c",
    "Colesterol Total e Frações (Lipidograma)",
    "Eletrocardiograma (ECG)",
    "Creatinina e Ureia (Função Renal)",
    "TSH e T4 Livre",
    "Exame de Urina (EAS)",
]

REGISTROS_HISTORICO_PADRAO = [
    "Acompanhamento ambulatorial registrado na ficha do paciente.",
    "Revisão de sinais vitais e orientações clínicas registradas.",
    "Solicitação de exames laboratoriais e reavaliação agendada.",
]


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            idade INTEGER NOT NULL,
            telefone TEXT NOT NULL,
            exame_pendente TEXT NOT NULL DEFAULT 'Nenhum',
            consulta_retorno TEXT NOT NULL DEFAULT 'Sem retorno pendente',
            risco_cirurgico TEXT NOT NULL DEFAULT 'Não avaliado',
            cirurgias TEXT NOT NULL DEFAULT 'Nenhuma cirurgia registrada',
            historico_saude TEXT NOT NULL DEFAULT '',
            evolucao TEXT NOT NULL DEFAULT 'Estável',
            classificacao_atendimento TEXT NOT NULL DEFAULT 'Eletivo / Rotina',
            samu_status TEXT NOT NULL DEFAULT 'Não acionado',
            samu_detalhes TEXT NOT NULL DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS consultas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER NOT NULL,
            especialidade TEXT NOT NULL,
            data_consulta TEXT NOT NULL,
            horario TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Agendada',
            FOREIGN KEY (paciente_id) REFERENCES pacientes(id) ON DELETE CASCADE
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS exames_laboratorio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER NOT NULL,
            tipo_exame TEXT NOT NULL,
            data_solicitacao TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pendente',
            resultado TEXT NOT NULL DEFAULT 'Aguardando resultado do laboratório',
            FOREIGN KEY (paciente_id) REFERENCES pacientes(id) ON DELETE CASCADE
        )
    """)

    # Semeia pacientes anteriores (incluindo Tales) apenas se a tabela estiver vazia
    total_pacientes = conn.execute("SELECT COUNT(*) AS qtd FROM pacientes").fetchone()["qtd"]
    if total_pacientes == 0:
        pacientes_iniciais = [
            (
                "Tales Almeida",
                34,
                "(31) 98811-2233",
                "Hemograma Completo",
                "Retorno em 15 dias com Cardiologia",
                "Baixo",
                "Apendicectomia (2017)",
                "Paciente com acompanhamento regular na clínica; sem alergias medicamentosas conhecidas.",
                "Melhora clínica",
                "Eletivo / Rotina",
                "Não acionado",
                "",
            ),
            (
                "Helena Souza",
                58,
                "(31) 98744-5566",
                "Eletrocardiograma (ECG)",
                "Retorno em 7 dias",
                "Moderado",
                "Colecistectomia (2020)",
                "Hipertensão arterial em acompanhamento; controle periódico de pressão.",
                "Estável",
                "Eletivo / Rotina",
                "Não acionado",
                "",
            ),
            (
                "João Silva",
                45,
                "(11) 99999-9999",
                "Glicemia em Jejum e HbA1c",
                "Sem retorno pendente",
                "Baixo",
                "Nenhuma cirurgia registrada",
                "Acompanhamento de rotina e orientação nutricional.",
                "Estável",
                "Eletivo / Rotina",
                "Não acionado",
                "",
            ),
            (
                "Mariana Costa",
                29,
                "(31) 99123-4567",
                "Nenhum",
                "Retorno em 30 dias com Dermatologia",
                "Não avaliado",
                "Nenhuma cirurgia registrada",
                "Histórico de acompanhamento dermatológico e exames laboratoriais em dia.",
                "Melhora clínica",
                "Urgência",
                "Não acionado",
                "",
            ),
        ]
        conn.executemany("""
            INSERT INTO pacientes (
                nome, idade, telefone, exame_pendente, consulta_retorno,
                risco_cirurgico, cirurgias, historico_saude, evolucao,
                classificacao_atendimento, samu_status, samu_detalhes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, pacientes_iniciais)

        tales_row = conn.execute("SELECT id FROM pacientes WHERE nome = 'Tales Almeida'").fetchone()
        helena_row = conn.execute("SELECT id FROM pacientes WHERE nome = 'Helena Souza'").fetchone()
        if tales_row:
            conn.execute("""
                INSERT INTO exames_laboratorio (paciente_id, tipo_exame, data_solicitacao, status, resultado)
                VALUES (?, ?, ?, ?, ?)
            """, (tales_row["id"], "Hemograma Completo", "2026-11-18", "Pendente", "Coleta realizada; aguardando laudo"))
        if helena_row:
            conn.execute("""
                INSERT INTO exames_laboratorio (paciente_id, tipo_exame, data_solicitacao, status, resultado)
                VALUES (?, ?, ?, ?, ?)
            """, (helena_row["id"], "Glicemia em Jejum e HbA1c", "2026-11-15", "Concluído", "HbA1c 5,6% — dentro dos parâmetros de referência"))

    conn.commit()
    conn.close()


def carregar_pacientes_como_lista():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM pacientes ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def carregar_consultas_como_lista():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT
            c.id,
            c.paciente_id,
            p.nome AS paciente_nome,
            p.telefone AS paciente_telefone,
            c.especialidade,
            c.data_consulta,
            c.horario,
            c.status
        FROM consultas c
        JOIN pacientes p ON c.paciente_id = p.id
        ORDER BY c.data_consulta ASC, c.horario ASC
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def carregar_exames_lab_como_lista():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT
            e.id,
            e.paciente_id,
            p.nome AS paciente_nome,
            p.telefone AS paciente_telefone,
            e.tipo_exame,
            e.data_solicitacao,
            e.status,
            e.resultado
        FROM exames_laboratorio e
        JOIN pacientes p ON e.paciente_id = p.id
        ORDER BY e.id DESC
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def calcular_estatisticas(pacientes, consultas, exames_lab):
    consultas_ativas = sum(1 for c in consultas if c["status"] == "Agendada")
    pendentes_exame = sum(
        1 for p in pacientes if p["exame_pendente"].strip().lower() not in ("", "nenhum", "não", "nao")
    )
    pendentes_retorno = sum(
        1 for p in pacientes if p["consulta_retorno"].strip().lower() not in ("", "sem retorno pendente", "nenhum", "não", "nao")
    )
    urgencias_emergencias = sum(
        1 for p in pacientes if p["classificacao_atendimento"] in ("Urgência", "Emergência")
    )
    samu_acionados = sum(
        1 for p in pacientes if p["samu_status"] == "SAMU Acionado"
    )
    lab_pendentes = sum(
        1 for e in exames_lab if e["status"] != "Concluído"
    )

    if not pacientes:
        return {
            "total": 0,
            "media_idade": 0,
            "mais_novo": None,
            "mais_velho": None,
            "consultas_ativas": consultas_ativas,
            "pendentes_exame": pendentes_exame,
            "pendentes_retorno": pendentes_retorno,
            "urgencias_emergencias": urgencias_emergencias,
            "samu_acionados": samu_acionados,
            "lab_pendentes": lab_pendentes,
        }

    total = len(pacientes)
    media_idade = round(sum(p["idade"] for p in pacientes) / total, 1)
    mais_novo = min(pacientes, key=lambda p: p["idade"])
    mais_velho = max(pacientes, key=lambda p: p["idade"])

    return {
        "total": total,
        "media_idade": media_idade,
        "mais_novo": mais_novo,
        "mais_velho": mais_velho,
        "consultas_ativas": consultas_ativas,
        "pendentes_exame": pendentes_exame,
        "pendentes_retorno": pendentes_retorno,
        "urgencias_emergencias": urgencias_emergencias,
        "samu_acionados": samu_acionados,
        "lab_pendentes": lab_pendentes,
    }


def verificar_controle_acesso(tipo_atendimento, A, B, C, D):
    if tipo_atendimento == "normal":
        liberado = (A and B and C) or (B and C and D)
        expressao = "(A ∧ B ∧ C) ∨ (B ∧ C ∧ D)"
        tipo_label = "Consulta Normal"
    else:
        liberado = C and (B or D)
        expressao = "C ∧ (B ∨ D)"
        tipo_label = "Emergência"

    motivos = []
    if not C:
        motivos.append("Não há médico disponível no horário (C = Falso).")
    if tipo_atendimento == "normal":
        if not B:
            motivos.append("Documentação (RG/CPF) pendente (B = Falso).")
        if not A and not D:
            motivos.append("Sem agendamento marcado (A = Falso) e com pagamentos pendentes (D = Falso).")
    else:
        if not B and not D:
            motivos.append("Sem documentos em dia (B = Falso) e sem pagamentos em dia (D = Falso).")

    return {
        "liberado": liberado,
        "tipo": tipo_label,
        "expressao": expressao,
        "variaveis": {"A": A, "B": B, "C": C, "D": D},
        "motivos": motivos,
    }


@app.route("/", methods=["GET"])
def index():
    todos_pacientes = carregar_pacientes_como_lista()
    todas_consultas = carregar_consultas_como_lista()
    todos_exames_lab = carregar_exames_lab_como_lista()
    busca = request.args.get("busca", "").strip()

    if busca:
        pacientes = [
            p for p in todos_pacientes
            if busca.lower() in p["nome"].lower()
            or busca.lower() in p["exame_pendente"].lower()
            or busca.lower() in p["classificacao_atendimento"].lower()
            or busca.lower() in p["evolucao"].lower()
            or busca.lower() in p["historico_saude"].lower()
        ]
    else:
        pacientes = todos_pacientes

    estatisticas = calcular_estatisticas(todos_pacientes, todas_consultas, todos_exames_lab)

    return render_template(
        "index.html",
        pacientes=pacientes,
        todos_pacientes=todos_pacientes,
        consultas=todas_consultas,
        exames_lab=todos_exames_lab,
        especialidades=ESPECIALIDADES_MEDICAS,
        riscos_cirurgicos=RISCOS_CIRURGICOS,
        evolucoes_paciente=EVOLUCOES_PACIENTE,
        classificacoes_atendimento=CLASSIFICACOES_ATENDIMENTO,
        exames_lab_padrao=EXAMES_LABORATORIAIS_PADRAO,
        estatisticas=estatisticas,
        busca=busca,
        resultado_acesso=None,
    )


@app.route("/cadastrar", methods=["POST"])
def cadastrar():
    nome = request.form.get("nome", "").strip()
    idade_str = request.form.get("idade", "").strip()
    telefone = request.form.get("telefone", "").strip()

    exame_pendente = request.form.get("exame_pendente", "").strip() or "Nenhum"
    consulta_retorno = request.form.get("consulta_retorno", "").strip() or "Sem retorno pendente"
    risco_cirurgico = request.form.get("risco_cirurgico", "Não avaliado").strip()
    cirurgias = request.form.get("cirurgias", "").strip() or "Nenhuma cirurgia registrada"
    historico_saude = request.form.get("historico_saude", "").strip()
    evolucao = request.form.get("evolucao", "Estável").strip()
    classificacao_atendimento = request.form.get("classificacao_atendimento", "Eletivo / Rotina").strip()
    samu_status = request.form.get("samu_status", "Não acionado").strip()
    samu_detalhes = request.form.get("samu_detalhes", "").strip()

    try:
        if not nome or not telefone:
            raise ValueError("Nome e telefone são obrigatórios.")
        idade = int(idade_str)
        if idade < 0 or idade > 130:
            raise ValueError("Informe uma idade válida entre 0 e 130 anos.")

        if risco_cirurgico not in RISCOS_CIRURGICOS:
            risco_cirurgico = "Não avaliado"
        if evolucao not in EVOLUCOES_PACIENTE:
            evolucao = "Estável"
        if classificacao_atendimento not in CLASSIFICACOES_ATENDIMENTO:
            classificacao_atendimento = "Eletivo / Rotina"
        if samu_status not in ("Não acionado", "SAMU Acionado"):
            samu_status = "Não acionado"

        if not historico_saude:
            historico_saude = "Cadastro inicial realizado na Clínica Vida+; acompanhamento clínico em curso."

        conn = get_db_connection()
        conn.execute("""
            INSERT INTO pacientes (
                nome, idade, telefone, exame_pendente, consulta_retorno,
                risco_cirurgico, cirurgias, historico_saude, evolucao,
                classificacao_atendimento, samu_status, samu_detalhes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            nome, idade, telefone, exame_pendente, consulta_retorno,
            risco_cirurgico, cirurgias, historico_saude, evolucao,
            classificacao_atendimento, samu_status, samu_detalhes
        ))
        conn.commit()
        conn.close()
        flash("Paciente e ficha clínica cadastrados com sucesso!", "sucesso")
    except ValueError as erro:
        flash(f"Erro de entrada: {erro}", "erro")

    return redirect(url_for("index"))


@app.route("/atualizar-ficha/<int:id>", methods=["POST"])
def atualizar_ficha(id):
    exame_pendente = request.form.get("exame_pendente", "").strip() or "Nenhum"
    consulta_retorno = request.form.get("consulta_retorno", "").strip() or "Sem retorno pendente"
    risco_cirurgico = request.form.get("risco_cirurgico", "Não avaliado").strip()
    cirurgias = request.form.get("cirurgias", "").strip() or "Nenhuma cirurgia registrada"
    historico_saude = request.form.get("historico_saude", "").strip()
    novo_registro_historico = request.form.get("novo_registro_historico", "").strip()
    evolucao = request.form.get("evolucao", "Estável").strip()
    classificacao_atendimento = request.form.get("classificacao_atendimento", "Eletivo / Rotina").strip()
    samu_status = request.form.get("samu_status", "Não acionado").strip()
    samu_detalhes = request.form.get("samu_detalhes", "").strip()

    if novo_registro_historico:
        data_hora = datetime.now().strftime("%d/%m/%Y %H:%M")
        entrada = f"[{data_hora}] {novo_registro_historico}"
        historico_saude = f"{historico_saude}\n{entrada}".strip() if historico_saude else entrada

    conn = get_db_connection()
    conn.execute("""
        UPDATE pacientes
        SET exame_pendente = ?,
            consulta_retorno = ?,
            risco_cirurgico = ?,
            cirurgias = ?,
            historico_saude = ?,
            evolucao = ?,
            classificacao_atendimento = ?,
            samu_status = ?,
            samu_detalhes = ?
        WHERE id = ?
    """, (
        exame_pendente, consulta_retorno, risco_cirurgico, cirurgias,
        historico_saude, evolucao, classificacao_atendimento, samu_status,
        samu_detalhes, id
    ))
    conn.commit()
    conn.close()

    flash("Informações e histórico do paciente atualizados com sucesso!", "sucesso")
    return redirect(url_for("index"))


@app.route("/adicionar-historico/<int:id>", methods=["POST"])
def adicionar_historico(id):
    conn = get_db_connection()
    paciente = conn.execute("SELECT id, historico_saude FROM pacientes WHERE id = ?", (id,)).fetchone()

    if not paciente:
        conn.close()
        flash("Paciente não encontrado.", "erro")
        return redirect(url_for("index"))

    texto_custom = request.form.get("texto_historico", "").strip()
    if not texto_custom:
        texto_custom = REGISTROS_HISTORICO_PADRAO[id % len(REGISTROS_HISTORICO_PADRAO)]

    data_hora = datetime.now().strftime("%d/%m/%Y %H:%M")
    novo_trecho = f"[{data_hora}] {texto_custom}"
    historico_atual = (paciente["historico_saude"] or "").strip()
    historico_atualizado = f"{historico_atual}\n{novo_trecho}".strip() if historico_atual else novo_trecho

    conn.execute(
        "UPDATE pacientes SET historico_saude = ? WHERE id = ?",
        (historico_atualizado, id),
    )
    conn.commit()
    conn.close()

    flash("Novo registro adicionado ao histórico do paciente!", "sucesso")
    return redirect(url_for("index"))


@app.route("/excluir/<int:id>", methods=["POST"])
def excluir(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM pacientes WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Paciente e registros vinculados removidos.", "sucesso")
    return redirect(url_for("index"))


@app.route("/agendar", methods=["POST"])
def agendar():
    paciente_id = request.form.get("paciente_id", "").strip()
    especialidade = request.form.get("especialidade", "").strip()
    data_consulta = request.form.get("data_consulta", "").strip()
    horario = request.form.get("horario", "").strip()

    if not (paciente_id.isdigit() and especialidade in ESPECIALIDADES_MEDICAS and data_consulta and horario):
        flash("Preencha todos os dados do agendamento corretamente.", "erro")
        return redirect(url_for("index"))

    conn = get_db_connection()
    conflito = conn.execute("""
        SELECT id FROM consultas
        WHERE especialidade = ? AND data_consulta = ? AND horario = ? AND status = 'Agendada'
    """, (especialidade, data_consulta, horario)).fetchone()

    if conflito:
        conn.close()
        flash(f"Já existe uma consulta agendada para {especialidade} nessa data e horário.", "erro")
        return redirect(url_for("index"))

    conn.execute("""
        INSERT INTO consultas (paciente_id, especialidade, data_consulta, horario, status)
        VALUES (?, ?, ?, ?, 'Agendada')
    """, (int(paciente_id), especialidade, data_consulta, horario))
    conn.commit()
    conn.close()

    flash("Consulta agendada com sucesso!", "sucesso")
    return redirect(url_for("index"))


@app.route("/cancelar-consulta/<int:id>", methods=["POST"])
def cancelar_consulta(id):
    conn = get_db_connection()
    conn.execute("UPDATE consultas SET status = 'Cancelada' WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Consulta cancelada com sucesso.", "sucesso")
    return redirect(url_for("index"))


@app.route("/excluir-consulta/<int:id>", methods=["POST"])
def excluir_consulta(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM consultas WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Registro da consulta excluído.", "sucesso")
    return redirect(url_for("index"))


@app.route("/laboratorio/solicitar", methods=["POST"])
def solicitar_exame_lab():
    paciente_id = request.form.get("paciente_id", "").strip()
    tipo_exame = request.form.get("tipo_exame", "").strip()
    data_solicitacao = request.form.get("data_solicitacao", "").strip() or datetime.now().strftime("%Y-%m-%d")

    if not (paciente_id.isdigit() and tipo_exame):
        flash("Selecione o paciente e o exame laboratorial.", "erro")
        return redirect(url_for("index"))

    conn = get_db_connection()
    conn.execute("""
        INSERT INTO exames_laboratorio (paciente_id, tipo_exame, data_solicitacao, status, resultado)
        VALUES (?, ?, ?, 'Pendente', 'Aguardando coleta / resultado do laboratório')
    """, (int(paciente_id), tipo_exame, data_solicitacao))
    conn.commit()
    conn.close()

    flash("Exame laboratorial registrado com sucesso!", "sucesso")
    return redirect(url_for("index"))


@app.route("/laboratorio/atualizar/<int:id>", methods=["POST"])
def atualizar_exame_lab(id):
    status = request.form.get("status", "Pendente").strip()
    resultado = request.form.get("resultado", "").strip() or "Aguardando resultado do laboratório"
    if status not in ("Pendente", "Em análise", "Concluído"):
        status = "Pendente"

    conn = get_db_connection()
    conn.execute("""
        UPDATE exames_laboratorio
        SET status = ?, resultado = ?
        WHERE id = ?
    """, (status, resultado, id))
    conn.commit()
    conn.close()

    flash("Resultado e status do exame laboratorial atualizados!", "sucesso")
    return redirect(url_for("index"))


@app.route("/laboratorio/excluir/<int:id>", methods=["POST"])
def excluir_exame_lab(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM exames_laboratorio WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Exame laboratorial removido.", "sucesso")
    return redirect(url_for("index"))


@app.route("/verificar-acesso", methods=["POST"])
def verificar_acesso():
    tipo_atendimento = request.form.get("tipo_atendimento", "normal")
    A = request.form.get("var_a") == "on"
    B = request.form.get("var_b") == "on"
    C = request.form.get("var_c") == "on"
    D = request.form.get("var_d") == "on"

    resultado_acesso = verificar_controle_acesso(tipo_atendimento, A, B, C, D)

    todos_pacientes = carregar_pacientes_como_lista()
    todas_consultas = carregar_consultas_como_lista()
    todos_exames_lab = carregar_exames_lab_como_lista()
    estatisticas = calcular_estatisticas(todos_pacientes, todas_consultas, todos_exames_lab)

    return render_template(
        "index.html",
        pacientes=todos_pacientes,
        todos_pacientes=todos_pacientes,
        consultas=todas_consultas,
        exames_lab=todos_exames_lab,
        especialidades=ESPECIALIDADES_MEDICAS,
        riscos_cirurgicos=RISCOS_CIRURGICOS,
        evolucoes_paciente=EVOLUCOES_PACIENTE,
        classificacoes_atendimento=CLASSIFICACOES_ATENDIMENTO,
        exames_lab_padrao=EXAMES_LABORATORIAIS_PADRAO,
        estatisticas=estatisticas,
        busca="",
        resultado_acesso=resultado_acesso,
    )


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)