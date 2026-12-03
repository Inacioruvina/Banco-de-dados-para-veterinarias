# services.py - Camada de servicos (listagens e DML) sem interacao por terminal
# Usada pelo servidor web; reaproveita src/operations.py nos relatorios e consultas.

import sys
from datetime import datetime
from pathlib import Path

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import operations  # noqa: E402


class NotFoundError(ValueError):
    """Registro nao encontrado (vira HTTP 404)."""


ESPECIES_VALIDAS = {
    "cão": "Cão", "cao": "Cao", "gato": "Gato", "ave": "Ave",
    "roedor": "Roedor", "coelho": "Coelho",
    "réptil": "Réptil", "reptil": "Reptil", "outro": "Outro",
}


# ── Utilitarios ──────────────────────────────────────────────────────────

# Converter resultado do cursor em lista de dicionarios
def _dicts(cursor):
    colunas = [c[0] for c in cursor.description]
    return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


# Converter tuplas em dicionarios com os nomes informados
def _com_colunas(linhas, colunas):
    return [dict(zip(colunas, linha)) for linha in linhas]


# Texto obrigatorio
def _obrigatorio(valor, rotulo):
    texto = str(valor or "").strip()
    if not texto:
        raise ValueError(f"{rotulo} é obrigatório.")
    return texto


# Texto opcional (vazio vira None)
def _opcional(valor):
    texto = str(valor).strip() if valor is not None else ""
    return texto or None


# Inteiro obrigatorio
def _inteiro(valor, rotulo, minimo=None, maximo=None):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValueError(f"{rotulo} deve ser um número inteiro.")
    if minimo is not None and numero < minimo:
        raise ValueError(f"{rotulo} deve ser maior ou igual a {minimo}.")
    if maximo is not None and numero > maximo:
        raise ValueError(f"{rotulo} deve ser menor ou igual a {maximo}.")
    return numero


# Decimal positivo
def _decimal(valor, rotulo, minimo=0.01):
    try:
        numero = float(str(valor).replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError(f"{rotulo} deve ser um número válido.")
    if numero < minimo:
        raise ValueError(f"{rotulo} deve ser maior ou igual a {minimo}.")
    return numero


# Data AAAA-MM-DD (opcional ou obrigatoria)
def _data(valor, rotulo, obrigatoria=True, nao_futura=False):
    texto = _opcional(valor)
    if texto is None:
        if obrigatoria:
            raise ValueError(f"{rotulo} é obrigatória.")
        return None
    try:
        dt = datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"{rotulo} deve estar no formato AAAA-MM-DD.")
    if nao_futura and dt > datetime.now().date():
        raise ValueError(f"{rotulo} não pode ser superior à data de hoje.")
    return texto


# Horario HH:MM
def _horario(valor, rotulo):
    texto = _obrigatorio(valor, rotulo)
    try:
        datetime.strptime(texto, "%H:%M")
    except ValueError:
        raise ValueError(f"{rotulo} deve estar no formato HH:MM.")
    return texto


# Executar DELETE/UPDATE exigindo ao menos uma linha afetada
def _exigir_linha(cursor, mensagem):
    if cursor.rowcount == 0:
        raise NotFoundError(mensagem)


# ── Clinicas ─────────────────────────────────────────────────────────────

# Listar clinicas com total de consultas (LEFT JOIN + COUNT)
def listar_clinicas(conexao):
    sql = """
        SELECT cl.id_clinica, cl.nome, cl.telefone, cl.endereco,
               COUNT(c.id_consulta) AS total_consultas
        FROM clinica AS cl
        LEFT JOIN consulta AS c ON c.id_clinica = cl.id_clinica
        GROUP BY cl.id_clinica, cl.nome, cl.telefone, cl.endereco
        ORDER BY cl.id_clinica
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return _dicts(cursor)
    finally:
        cursor.close()


# Cadastrar clinica
def criar_clinica(conexao, dados):
    nome = _obrigatorio(dados.get("nome"), "Nome da clínica")
    sql = "INSERT INTO clinica (nome, telefone, endereco) VALUES (?, ?, ?) RETURNING id_clinica"
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (nome, _opcional(dados.get("telefone")), _opcional(dados.get("endereco"))))
        return {"id_clinica": cursor.fetchone()[0]}
    finally:
        cursor.close()


# ── Veterinarios ─────────────────────────────────────────────────────────

# Listar veterinarios com filtros opcionais (LIKE com coringa '_' e clinica)
def listar_veterinarios(conexao, crmv_padrao=None, id_clinica=None):
    sql = """
        SELECT v.id_veterinario, v.nome, v.crmv, v.telefone, v.especialidade,
               v.id_clinica, cl.nome AS clinica
        FROM veterinario AS v
        JOIN clinica AS cl ON cl.id_clinica = v.id_clinica
    """
    condicoes, params = [], []
    if _opcional(crmv_padrao):
        condicoes.append("v.crmv LIKE ?")
        params.append(crmv_padrao.strip())
    if _opcional(id_clinica):
        condicoes.append("v.id_clinica = ?")
        params.append(_inteiro(id_clinica, "Clínica"))
    if condicoes:
        sql += " WHERE " + " AND ".join(condicoes)
    sql += " ORDER BY v.nome"
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, tuple(params))
        return _dicts(cursor)
    finally:
        cursor.close()


# Cadastrar veterinario
def criar_veterinario(conexao, dados):
    nome = _obrigatorio(dados.get("nome"), "Nome do veterinário")
    id_clinica = _inteiro(dados.get("id_clinica"), "Clínica", minimo=1)
    especialidade = _opcional(dados.get("especialidade")) or "Clínica Geral"
    sql = """
        INSERT INTO veterinario (nome, crmv, telefone, especialidade, id_clinica)
        VALUES (?, ?, ?, ?, ?)
        RETURNING id_veterinario
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (nome, _opcional(dados.get("crmv")), _opcional(dados.get("telefone")),
                             especialidade, id_clinica))
        return {"id_veterinario": cursor.fetchone()[0]}
    finally:
        cursor.close()


# Atualizar telefone, especialidade e clinica do veterinario
def atualizar_veterinario(conexao, id_veterinario, dados):
    id_clinica = _opcional(dados.get("id_clinica"))
    id_clinica = _inteiro(id_clinica, "Clínica", minimo=1) if id_clinica else None
    sql = """
        UPDATE veterinario
        SET telefone      = COALESCE(?, telefone),
            especialidade = COALESCE(?, especialidade),
            id_clinica    = COALESCE(?, id_clinica)
        WHERE id_veterinario = ?
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (_opcional(dados.get("telefone")), _opcional(dados.get("especialidade")),
                             id_clinica, id_veterinario))
        _exigir_linha(cursor, f"Veterinário {id_veterinario} não encontrado.")
        return {}
    finally:
        cursor.close()


# Remover veterinario (consultas e vacinas ficam com id_veterinario NULL)
def remover_veterinario(conexao, id_veterinario):
    cursor = conexao.cursor()
    try:
        cursor.execute("DELETE FROM veterinario WHERE id_veterinario = ?", (id_veterinario,))
        _exigir_linha(cursor, f"Veterinário {id_veterinario} não encontrado.")
        return {}
    finally:
        cursor.close()


# ── Clientes ─────────────────────────────────────────────────────────────

# Listar clientes por nome ou CPF (ILIKE)
def listar_clientes(conexao, q=None, id_clinica=None):
    sql = """
        SELECT c.id_cliente, c.nome, c.cpf, c.telefone, c.endereco,
               c.id_clinica, cl.nome AS clinica
        FROM cliente AS c
        JOIN clinica AS cl ON cl.id_clinica = c.id_clinica
    """
    condicoes, params = [], []
    if _opcional(q):
        condicoes.append("(c.nome ILIKE ? OR c.cpf ILIKE ?)")
        params.extend([f"%{q.strip()}%", f"%{q.strip()}%"])
    if _opcional(id_clinica):
        condicoes.append("c.id_clinica = ?")
        params.append(_inteiro(id_clinica, "Clínica"))
    if condicoes:
        sql += " WHERE " + " AND ".join(condicoes)
    sql += " ORDER BY c.nome"
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, tuple(params))
        return _dicts(cursor)
    finally:
        cursor.close()


# Cadastrar cliente
def criar_cliente(conexao, dados):
    nome = _obrigatorio(dados.get("nome"), "Nome do tutor")
    id_clinica = _inteiro(dados.get("id_clinica"), "Clínica", minimo=1)
    sql = """
        INSERT INTO cliente (nome, cpf, telefone, endereco, id_clinica)
        VALUES (?, ?, ?, ?, ?)
        RETURNING id_cliente
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (nome, _opcional(dados.get("cpf")), _opcional(dados.get("telefone")),
                             _opcional(dados.get("endereco")), id_clinica))
        return {"id_cliente": cursor.fetchone()[0]}
    finally:
        cursor.close()


# Atualizar telefone e endereco do cliente
def atualizar_cliente(conexao, id_cliente, dados):
    sql = """
        UPDATE cliente
        SET telefone = COALESCE(?, telefone),
            endereco = COALESCE(?, endereco)
        WHERE id_cliente = ?
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (_opcional(dados.get("telefone")), _opcional(dados.get("endereco")), id_cliente))
        _exigir_linha(cursor, f"Tutor {id_cliente} não encontrado.")
        return {}
    finally:
        cursor.close()


# ── Animais ──────────────────────────────────────────────────────────────

# Listar animais combinando ILIKE, LIKE, peso minimo, BETWEEN e ID
def listar_animais(conexao, nome=None, prefixo=None, peso_min=None,
                   faixa_min=None, faixa_max=None, id_animal=None):
    sql = """
        SELECT a.id_animal, a.nome, a.especie, a.raca, a.sexo, a.data_de_nascimento,
               a.peso, a.id_cliente, c.nome AS tutor
        FROM animal AS a
        JOIN cliente AS c ON c.id_cliente = a.id_cliente
    """
    condicoes, params = [], []
    if _opcional(id_animal):
        condicoes.append("a.id_animal = ?")
        params.append(_inteiro(id_animal, "ID do animal"))
    if _opcional(nome):
        condicoes.append("a.nome ILIKE ?")
        params.append(f"%{nome.strip()}%")
    if _opcional(prefixo):
        condicoes.append("a.nome LIKE ?")
        params.append(f"{prefixo.strip()}%")
    if _opcional(peso_min):
        condicoes.append("a.peso > ?")
        params.append(_decimal(peso_min, "Peso mínimo", minimo=0))
    if _opcional(faixa_min) and _opcional(faixa_max):
        condicoes.append("a.peso BETWEEN ? AND ?")
        params.extend([_decimal(faixa_min, "Peso mínimo da faixa", 0), _decimal(faixa_max, "Peso máximo da faixa", 0)])
    if condicoes:
        sql += " WHERE " + " AND ".join(condicoes)
    sql += " ORDER BY a.id_animal"
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, tuple(params))
        return _dicts(cursor)
    finally:
        cursor.close()


# Ficha resumida do animal (fetchone)
def ficha_animal(conexao, id_animal):
    linha = operations.buscar_resumo_animal_por_id(conexao, id_animal)
    if not linha:
        raise NotFoundError(f"Animal {id_animal} não encontrado.")
    colunas = ["id_animal", "nome", "especie", "raca", "peso", "total_consultas", "total_vacinas"]
    return dict(zip(colunas, linha))


# Cadastrar animal e prontuario inicial
def criar_animal(conexao, dados):
    nome = _obrigatorio(dados.get("nome"), "Nome do pet")
    id_cliente = _inteiro(dados.get("id_cliente"), "Tutor", minimo=1)
    especie = ESPECIES_VALIDAS.get(str(dados.get("especie", "")).strip().lower())
    if not especie:
        raise ValueError("Espécie inválida. Use Cão/Cao, Gato, Ave, Roedor, Coelho, Réptil/Reptil ou Outro.")
    sexo = str(dados.get("sexo", "")).strip().upper()
    if sexo not in ("F", "M"):
        raise ValueError("Sexo deve ser F (Fêmea) ou M (Macho).")
    raca = _opcional(dados.get("raca")) or "SRD"
    nascimento = _data(dados.get("data_de_nascimento"), "Data de nascimento", obrigatoria=False, nao_futura=True)
    peso = _decimal(dados.get("peso"), "Peso")

    cursor = conexao.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO animal (nome, especie, raca, sexo, data_de_nascimento, peso, id_cliente)
            VALUES (?, ?, ?, ?, CAST(? AS DATE), ?, ?)
            RETURNING id_animal
            """,
            (nome, especie, raca, sexo, nascimento, peso, id_cliente),
        )
        id_animal = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO prontuario (nome, historico_saude, observacoes, id_animal)
            VALUES (?, 'Prontuário aberto no cadastro.', 'Primeiro registro.', ?)
            """,
            (f"Prontuário {nome}", id_animal),
        )
        return {"id_animal": id_animal}
    finally:
        cursor.close()


# Atualizar peso e raca do animal
def atualizar_animal(conexao, id_animal, dados):
    peso = _decimal(dados.get("peso"), "Peso")
    sql = "UPDATE animal SET peso = ?, raca = COALESCE(?, raca) WHERE id_animal = ?"
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (peso, _opcional(dados.get("raca")), id_animal))
        _exigir_linha(cursor, f"Animal {id_animal} não encontrado.")
        return {}
    finally:
        cursor.close()


# Remover animal (bloqueado por RESTRICT se tiver consultas)
def remover_animal(conexao, id_animal):
    cursor = conexao.cursor()
    try:
        cursor.execute("DELETE FROM animal WHERE id_animal = ?", (id_animal,))
        _exigir_linha(cursor, f"Animal {id_animal} não encontrado.")
        return {}
    finally:
        cursor.close()


# Contatos unificados (UNION)
def listar_contatos(conexao):
    return _com_colunas(operations.unified_contact_list(conexao), ["nome", "telefone", "origem"])


# ── Agendamentos ─────────────────────────────────────────────────────────

# Listar agendamentos pela view vw_agendamentos_resumo
def listar_agendamentos(conexao, id_clinica=None, id_veterinario=None):
    sql = """
        SELECT id_consulta, data_de_atendimento, horario, status, motivo, diagnostico,
               animal, veterinario, clinica, id_clinica, id_veterinario
        FROM vw_agendamentos_resumo
    """
    condicoes, params = [], []
    if _opcional(id_clinica):
        condicoes.append("id_clinica = ?")
        params.append(_inteiro(id_clinica, "Clínica"))
    if _opcional(id_veterinario):
        condicoes.append("id_veterinario = ?")
        params.append(_inteiro(id_veterinario, "Veterinário"))
    if condicoes:
        sql += " WHERE " + " AND ".join(condicoes)
    sql += " ORDER BY data_de_atendimento DESC, horario DESC, id_consulta DESC"
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, tuple(params))
        return _dicts(cursor)
    finally:
        cursor.close()


# Agendar consulta (clinica herdada do veterinario)
def criar_agendamento(conexao, dados):
    id_animal = _inteiro(dados.get("id_animal"), "Animal", minimo=1)
    id_veterinario = _inteiro(dados.get("id_veterinario"), "Veterinário", minimo=1)
    data = _data(dados.get("data_de_atendimento"), "Data do atendimento")
    horario = _horario(dados.get("horario"), "Horário")
    motivo = _opcional(dados.get("motivo")) or "Consulta Geral"
    sql = """
        INSERT INTO consulta (data_de_atendimento, horario, status, motivo,
                              id_animal, id_veterinario, id_clinica)
        SELECT CAST(? AS DATE), CAST(? AS TIME), 'Agendada', ?, ?, v.id_veterinario, v.id_clinica
        FROM veterinario AS v
        WHERE v.id_veterinario = ?
        RETURNING id_consulta
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (data, horario, motivo, id_animal, id_veterinario))
        linha = cursor.fetchone()
        if not linha:
            raise NotFoundError(f"Veterinário {id_veterinario} não encontrado.")
        return {"id_consulta": linha[0]}
    finally:
        cursor.close()


# Concluir consulta via procedure sp_concluir_consulta
def concluir_consulta(conexao, id_consulta, dados):
    diagnostico = _obrigatorio(dados.get("diagnostico"), "Diagnóstico")
    cursor = conexao.cursor()
    try:
        cursor.execute("CALL sp_concluir_consulta(?, ?, ?)",
                       (id_consulta, diagnostico, _opcional(dados.get("observacoes"))))
        return {}
    finally:
        cursor.close()


# Remover agendamento
def remover_agendamento(conexao, id_consulta):
    cursor = conexao.cursor()
    try:
        cursor.execute("DELETE FROM consulta WHERE id_consulta = ?", (id_consulta,))
        _exigir_linha(cursor, f"Consulta {id_consulta} não encontrada.")
        return {}
    finally:
        cursor.close()


# ── Vacinas ──────────────────────────────────────────────────────────────

# Carteira vacinal consolidada (STRING_AGG / ARRAY_AGG)
def carteira_vacinal(conexao):
    return _com_colunas(operations.carteira_vacinal_consolidada(conexao),
                        ["id_animal", "animal", "vacinas_texto", "vacinas_array"])


# Buscar animais por vacina (subconsulta IN)
def buscar_por_vacina(conexao, nome):
    nome = _obrigatorio(nome, "Nome da vacina")
    return _com_colunas(operations.find_vaccinated_animals(conexao, nome), ["nome", "especie"])


# Calendario de reforcos (WITH RECURSIVE)
def reforcos(conexao, id_animal=None, qtd=3):
    id_animal = _inteiro(id_animal, "ID do animal", minimo=1) if _opcional(id_animal) else None
    qtd = _inteiro(qtd, "Quantidade de reforços", minimo=1)
    linhas = operations.calendario_reforcos_recursivo(conexao, id_animal=id_animal, qtd_reforcos=qtd)
    return _com_colunas(linhas, ["id_animal", "animal", "nome_vacina", "numero_reforco", "data_prevista"])


# Registrar aplicacao de vacina (dispara trigger do prontuario)
def registrar_vacina(conexao, dados):
    id_animal = _inteiro(dados.get("id_animal"), "Animal", minimo=1)
    id_veterinario = _inteiro(dados.get("id_veterinario"), "Veterinário", minimo=1)
    nome_vacina = _obrigatorio(dados.get("nome_vacina"), "Nome da vacina")
    aplicacao = _data(dados.get("data_aplicacao"), "Data de aplicação", nao_futura=True)
    dose = _inteiro(dados.get("numero_da_dose"), "Número da dose", minimo=1, maximo=20)
    proxima = _data(dados.get("proxima_dose"), "Próxima dose", obrigatoria=False)
    if proxima and proxima < aplicacao:
        raise ValueError("A próxima dose não pode ser anterior à data de aplicação.")
    sql = """
        INSERT INTO cartao_vacina (nome_vacina, data_aplicacao, numero_da_dose, proxima_dose,
                                   observacoes, id_animal, id_veterinario)
        VALUES (?, CAST(? AS DATE), ?, CAST(? AS DATE), ?, ?, ?)
        RETURNING id_vacina
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (nome_vacina, aplicacao, dose, proxima, _opcional(dados.get("observacoes")),
                             id_animal, id_veterinario))
        return {"id_vacina": cursor.fetchone()[0]}
    finally:
        cursor.close()


# Atualizar status das vacinas do animal (UPDATE com CASE WHEN)
def atualizar_status_vacinas(conexao, id_animal):
    id_animal = _inteiro(id_animal, "Animal", minimo=1)
    sql = """
        UPDATE cartao_vacina
        SET observacoes = CASE
            WHEN proxima_dose IS NULL                              THEN 'Esquema vacinal concluido'
            WHEN proxima_dose <  CURRENT_DATE                      THEN 'Dose atrasada - reagendar'
            WHEN proxima_dose <= CURRENT_DATE + INTERVAL '30 days' THEN 'Dose proxima - avisar tutor'
            ELSE 'Vacinacao em dia'
        END
        WHERE id_animal = ?
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (id_animal,))
        _exigir_linha(cursor, f"Nenhuma vacina encontrada para o animal {id_animal}.")
        return {"atualizados": cursor.rowcount}
    finally:
        cursor.close()


# ── Prontuarios ──────────────────────────────────────────────────────────

# Listar prontuarios (view, filtros IS [NOT] NULL ou NATURAL JOIN)
def listar_prontuarios(conexao, filtro="todos"):
    colunas = ["id_prontuario", "id_animal", "nome", "animal", "especie",
               "alergias", "historico_saude", "observacoes"]
    if filtro == "natural_join":
        linhas = operations.listar_animais_prontuario_natural_join(conexao)
        return [{"id_prontuario": None, "id_animal": l[0], "nome": None, "animal": l[1], "especie": l[2],
                 "alergias": l[4], "historico_saude": l[3], "observacoes": None} for l in linhas]
    if filtro not in ("todos", "com_alergia", "sem_alergia"):
        raise ValueError("Filtro de prontuários inválido.")
    sql = """
        SELECT v.id_prontuario, v.id_animal, v.nome, v.animal, v.especie,
               v.alergias, v.historico_saude, v.observacoes
        FROM vw_prontuario_resumido AS v
        JOIN prontuario AS p ON p.id_prontuario = v.id_prontuario
    """
    if filtro == "com_alergia":
        sql += " WHERE p.alergias IS NOT NULL"
    elif filtro == "sem_alergia":
        sql += " WHERE p.alergias IS NULL"
    sql += " ORDER BY v.animal"
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return _com_colunas(cursor.fetchall(), colunas)
    finally:
        cursor.close()


# Atualizar alergias e observacoes do prontuario
def atualizar_prontuario(conexao, id_animal, dados):
    sql = """
        UPDATE prontuario
        SET alergias    = ?,
            observacoes = COALESCE(?, observacoes)
        WHERE id_animal = ?
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (_opcional(dados.get("alergias")), _opcional(dados.get("observacoes")), id_animal))
        _exigir_linha(cursor, f"Prontuário do animal {id_animal} não encontrado.")
        return {}
    finally:
        cursor.close()


# ── Auditoria ────────────────────────────────────────────────────────────

# Constraints CHECK ativas
def auditoria_constraints(conexao):
    return _com_colunas(operations.listar_constraints_check(conexao), ["nome", "tabela", "definicao"])


# Triggers ativos
def auditoria_triggers(conexao):
    return _com_colunas(operations.listar_triggers_banco(conexao), ["nome", "tabela", "funcao"])
