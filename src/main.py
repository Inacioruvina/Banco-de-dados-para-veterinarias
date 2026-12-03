# main.py - Sistema operacional da rede veterinaria (Palmas - TO)

import sys
from datetime import datetime
from pathlib import Path

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import pyodbc  # noqa: E402
from connection import get_connection  # noqa: E402


# Contar registros para validar dependencias
def _contar_registros(cursor, tabela: str) -> int:
    tabelas_validas = {
        "clinica", "cliente", "veterinario",
        "animal", "prontuario", "consulta", "cartao_vacina",
    }
    if tabela not in tabelas_validas:
        raise ValueError(f"Tabela inválida: {tabela}")
    cursor.execute(f"SELECT COUNT(*) FROM {tabela}")
    return cursor.fetchone()[0]


# Ler inteiro dentro de uma faixa
def _ler_int_faixa(mensagem: str, min_val: int, max_val: int) -> int:
    while True:
        try:
            val = int(input(mensagem).strip())
            if min_val <= val <= max_val:
                return val
            print(f"Opção inválida! Escolha um número entre {min_val} e {max_val}.")
        except ValueError:
            print("Entrada inválida! Digite um número inteiro.")


# Ler inteiro positivo
def _ler_int_positivo(mensagem: str) -> int:
    while True:
        try:
            val = int(input(mensagem).strip())
            if val >= 1:
                return val
            print("Digite um número inteiro maior ou igual a 1.")
        except ValueError:
            print("Entrada inválida! Digite um número inteiro.")


# Ler numero decimal
def _ler_float(mensagem: str, minimo: float = 0.01) -> float:
    while True:
        try:
            val = float(input(mensagem).strip().replace(",", "."))
            if val >= minimo:
                return val
            print(f"O valor deve ser maior ou igual a {minimo}.")
        except ValueError:
            print("Entrada inválida! Digite um número válido (ex: 12.5).")


# Ler data no formato AAAA-MM-DD
def _ler_data(mensagem: str, permite_vazio: bool = False, no_futuro: bool = False) -> str | None:
    while True:
        entrada = input(mensagem).strip()
        if permite_vazio and not entrada:
            return None
        try:
            dt = datetime.strptime(entrada, "%Y-%m-%d").date()
            if not no_futuro and dt > datetime.now().date():
                print("A data não pode ser superior à data de hoje.")
                continue
            return entrada
        except ValueError:
            print("Formato inválido! Utilize o padrão AAAA-MM-DD (ex: 2026-05-20).")


# Ler horario no formato HH:MM
def _ler_horario(mensagem: str) -> str:
    while True:
        entrada = input(mensagem).strip()
        try:
            datetime.strptime(entrada, "%H:%M")
            return entrada
        except ValueError:
            print("Formato inválido! Utilize o padrão HH:MM (ex: 14:30).")


# Selecionar clinica cadastrada
def selecionar_clinica(cursor, permitir_todas: bool = False) -> tuple[int | None, str | None]:
    while True:
        cursor.execute("SELECT id_clinica, nome, endereco FROM clinica ORDER BY id_clinica")
        clinicas = cursor.fetchall()
        if not clinicas:
            print("\n[Aviso] Nenhuma clínica cadastrada no banco de dados.")
            cadastrar = input("Deseja cadastrar uma clínica agora? (s/n): ").strip().lower()
            if cadastrar == "s":
                novo_id, nome = cadastrar_clinica(cursor)
                if novo_id:
                    return novo_id, nome
            return None, None

        print("\n--- Clínicas Cadastradas (Palmas - TO) ---")
        for idx, (id_c, nome, end) in enumerate(clinicas, 1):
            print(f"  [{idx}] {nome} ({end or 'Sem endereço informado'})")
        if permitir_todas:
            print(f"  [{len(clinicas) + 1}] Todas as Unidades da Rede")
            print("  [0] Cancelar")
            escolha = _ler_int_faixa("Escolha a clínica: ", 0, len(clinicas) + 1)
            if escolha == 0:
                return None, "__CANCEL__"
            if escolha == len(clinicas) + 1:
                return None, "Todas as Unidades"
            id_c, nome, _ = clinicas[escolha - 1]
            return id_c, nome

        print(f"  [{len(clinicas) + 1}] + Cadastrar Nova Clínica")
        print("  [0] Cancelar")
        escolha = _ler_int_faixa("Escolha a clínica: ", 0, len(clinicas) + 1)
        if escolha == 0:
            return None, None
        if escolha == len(clinicas) + 1:
            novo_id, nome = cadastrar_clinica(cursor)
            if novo_id:
                return novo_id, nome
            continue

        id_c, nome, _ = clinicas[escolha - 1]
        return id_c, nome


# Buscar ou selecionar cliente por nome ou CPF
def selecionar_ou_buscar_cliente(cursor) -> tuple[int | None, str | None]:
    while True:
        termo = input("\nNome ou CPF do Tutor/Cliente (ou '0' para cancelar): ").strip()
        if termo == "0":
            return None, None
        if not termo:
            print("Digite um nome ou CPF para pesquisar.")
            continue

        sql = """
            SELECT id_cliente, nome, cpf, telefone
            FROM cliente
            WHERE nome ILIKE ? OR cpf ILIKE ?
            ORDER BY nome
        """
        cursor.execute(sql, (f"%{termo}%", f"%{termo}%"))
        clientes = cursor.fetchall()

        if not clientes:
            print(f"Nenhum tutor encontrado com '{termo}'.")
            cadastrar = input("Deseja cadastrar esse novo tutor agora? (s/n): ").strip().lower()
            if cadastrar == "s":
                novo_id = cadastrar_cliente(cursor, nome_sugerido=termo)
                if novo_id:
                    return novo_id, termo
            continue

        if len(clientes) == 1:
            id_c, nome, cpf, tel = clientes[0]
            print(f"-> Tutor selecionado: {nome} (CPF: {cpf or 'N/A'}, Tel: {tel or 'N/A'})")
            return id_c, nome

        print(f"\nForam encontrados {len(clientes)} tutores:")
        for idx, (id_c, nome, cpf, tel) in enumerate(clientes, 1):
            print(f"  [{idx}] {nome} | CPF: {cpf or 'N/A'} | Tel: {tel or 'N/A'}")
        print("  [0] Fazer outra busca")

        escolha = _ler_int_faixa("Selecione o número correspondente: ", 0, len(clientes))
        if escolha == 0:
            continue
        id_c, nome, _, _ = clientes[escolha - 1]
        return id_c, nome


# Buscar ou selecionar animal por nome
def selecionar_ou_buscar_animal(cursor) -> tuple[int | None, str | None]:
    while True:
        termo = input("\nNome do Animal (ou '0' para cancelar): ").strip()
        if termo == "0":
            return None, None
        if not termo:
            print("Digite o nome do animal para buscar.")
            continue

        sql = """
            SELECT a.id_animal, a.nome, a.especie, a.raca, c.nome AS tutor
            FROM animal a
            JOIN cliente c ON a.id_cliente = c.id_cliente
            WHERE a.nome ILIKE ?
            ORDER BY a.nome
        """
        cursor.execute(sql, (f"%{termo}%",))
        animais = cursor.fetchall()

        if not animais:
            print(f"Nenhum animal cadastrado com o nome '{termo}'.")
            cadastrar = input("Deseja cadastrar esse novo animal agora? (s/n): ").strip().lower()
            if cadastrar == "s":
                novo_id = cadastrar_animal(cursor, nome_sugerido=termo)
                if novo_id:
                    return novo_id, termo
            continue

        if len(animais) == 1:
            id_a, nome, esp, raca, tutor = animais[0]
            print(f"-> Animal selecionado: {nome} ({esp} - {raca}) | Tutor: {tutor}")
            return id_a, nome

        print(f"\nForam encontrados {len(animais)} animais com esse nome:")
        for idx, (id_a, nome, esp, raca, tutor) in enumerate(animais, 1):
            print(f"  [{idx}] {nome} ({esp} - {raca}) | Tutor: {tutor}")
        print("  [0] Fazer outra busca")

        escolha = _ler_int_faixa("Selecione o animal correspondente: ", 0, len(animais))
        if escolha == 0:
            continue
        id_a, nome, _, _, _ = animais[escolha - 1]
        return id_a, nome


# Selecionar veterinario cadastrado
def selecionar_veterinario(cursor) -> tuple[int | None, int | None, str | None]:
    cursor.execute("""
        SELECT v.id_veterinario, v.nome, v.especialidade, c.nome AS clinica, v.id_clinica
        FROM veterinario v
        JOIN clinica c ON v.id_clinica = c.id_clinica
        ORDER BY v.nome
    """)
    vets = cursor.fetchall()
    if not vets:
        print("\n[Aviso] Nenhum veterinário cadastrado no sistema.")
        cadastrar = input("Deseja cadastrar um veterinário agora? (s/n): ").strip().lower()
        if cadastrar == "s":
            return cadastrar_veterinario(cursor)
        return None, None, None

    print("\n--- Selecione o Veterinário ---")
    for idx, (id_v, nome, esp, clinica, id_c) in enumerate(vets, 1):
        print(f"  [{idx}] {nome} ({esp}) | Clínica: {clinica}")
    print("  [0] Cancelar")

    escolha = _ler_int_faixa("Escolha o número do veterinário: ", 0, len(vets))
    if escolha == 0:
        return None, None, None
    id_v, nome, _, _, id_c = vets[escolha - 1]
    return id_v, id_c, nome


# Cadastrar nova clinica
def cadastrar_clinica(cursor) -> tuple[int | None, str | None]:
    print("\n-- Cadastro de Nova Clínica Veterinária --")
    nome = input("Nome da Clínica (ex: Clínica Vet Palmas Centro): ").strip()
    while not nome:
        nome = input("O nome da clínica é obrigatório. Digite o nome: ").strip()

    telefone = input("Telefone de contato (ex: (63) 3215-0000): ").strip() or None
    endereco = input("Endereço completo (Quadra, Avenida, Palmas - TO): ").strip() or None

    sql = """
        INSERT INTO clinica (nome, telefone, endereco)
        VALUES (?, ?, ?)
        RETURNING id_clinica
    """
    cursor.execute(sql, (nome, telefone, endereco))
    id_novo = cursor.fetchone()[0]
    print(f"\nClínica '{nome}' cadastrada com sucesso (ID: {id_novo})!")
    return id_novo, nome


# Cadastrar novo cliente
def cadastrar_cliente(cursor, nome_sugerido: str = "") -> int | None:
    print("\n-- Cadastro de Novo Tutor (Cliente) --")

    id_clinica = None
    nome_clinica = None
    if _contar_registros(cursor, "clinica") == 0:
        print("\n[Dependência não atendida] Cadastre uma clínica antes de cadastrar clientes.")
        if input("Deseja cadastrar uma clínica agora? (s/n): ").strip().lower() == "s":
            id_clinica, nome_clinica = cadastrar_clinica(cursor)
            if not id_clinica:
                return None
        else:
            print("Operação cancelada.")
            return None

    if nome_sugerido:
        nome = input(f"Nome completo [{nome_sugerido}]: ").strip() or nome_sugerido
    else:
        nome = input("Nome completo: ").strip()
        while not nome:
            nome = input("Nome é obrigatório. Digite o nome: ").strip()

    cpf = input("CPF (ex: 000.000.000-00): ").strip() or None
    telefone = input("Telefone de contato (ex: (63) 99999-0000): ").strip() or None
    endereco = input("Endereço em Palmas - TO: ").strip() or None

    if id_clinica is None:
        id_clinica, nome_clinica = selecionar_clinica(cursor)
        if not id_clinica:
            print("Cadastro de tutor cancelado.")
            return None

    sql = """
        INSERT INTO cliente (nome, cpf, telefone, endereco, id_clinica)
        VALUES (?, ?, ?, ?, ?)
        RETURNING id_cliente
    """
    cursor.execute(sql, (nome, cpf, telefone, endereco, id_clinica))
    id_novo = cursor.fetchone()[0]
    print(f"\nTutor '{nome}' cadastrado com sucesso (ID: {id_novo}) na {nome_clinica}!")
    return id_novo


# Cadastrar novo veterinario
def cadastrar_veterinario(cursor) -> tuple[int | None, int | None, str | None]:
    print("\n-- Cadastro de Funcionário / Veterinário --")

    id_clinica = None
    nome_clinica = None
    if _contar_registros(cursor, "clinica") == 0:
        print("\n[Dependência não atendida] Cadastre uma clínica antes de cadastrar veterinários.")
        if input("Deseja cadastrar uma clínica agora? (s/n): ").strip().lower() == "s":
            id_clinica, nome_clinica = cadastrar_clinica(cursor)
            if not id_clinica:
                return None, None, None
        else:
            print("Operação cancelada.")
            return None, None, None

    nome = input("Nome completo (ex: Dr. Carlos Silva): ").strip()
    while not nome:
        nome = input("Nome é obrigatório: ").strip()

    crmv = input("CRMV (ex: CRMV-TO 1234): ").strip() or None
    telefone = input("Telefone de contato (ex: (63) 98100-0000): ").strip() or None
    especialidade = input("Especialidade (ex: Clínica Geral, Cirurgia, Felinos): ").strip() or "Clínica Geral"

    if id_clinica is None:
        id_clinica, nome_clinica = selecionar_clinica(cursor)
        if not id_clinica:
            print("Cadastro cancelado.")
            return None, None, None

    sql = """
        INSERT INTO veterinario (nome, crmv, telefone, especialidade, id_clinica)
        VALUES (?, ?, ?, ?, ?)
        RETURNING id_veterinario
    """
    cursor.execute(sql, (nome, crmv, telefone, especialidade, id_clinica))
    id_novo = cursor.fetchone()[0]
    print(f"\nVeterinário '{nome}' cadastrado com sucesso (ID: {id_novo}) na {nome_clinica}!")
    return id_novo, id_clinica, nome


# Cadastrar animal e prontuario inicial
def cadastrar_animal(cursor, nome_sugerido: str = "") -> int | None:
    print("\n-- Cadastro de Novo Animal (Pet) --")

    if _contar_registros(cursor, "cliente") == 0:
        print("\n[Dependência não atendida] Cadastre um cliente antes de cadastrar animais.")
        if input("Deseja cadastrar um novo tutor agora? (s/n): ").strip().lower() == "s":
            if not cadastrar_cliente(cursor):
                return None
        else:
            print("Operação cancelada.")
            return None

    if nome_sugerido:
        nome = input(f"Nome do Pet [{nome_sugerido}]: ").strip() or nome_sugerido
    else:
        nome = input("Nome do Pet: ").strip()
        while not nome:
            nome = input("Nome é obrigatório: ").strip()

    print("\nIdentificação do Tutor (Cliente):")
    id_cliente, _ = selecionar_ou_buscar_cliente(cursor)
    if not id_cliente:
        print("Cadastro do animal cancelado.")
        return None

    especies_validas = {
        "cão": "Cão", "cao": "Cao", "gato": "Gato", "ave": "Ave",
        "roedor": "Roedor", "coelho": "Coelho",
        "réptil": "Réptil", "reptil": "Reptil", "outro": "Outro",
    }
    print("\nEspécies aceitas: Cão (ou Cao), Gato, Ave, Roedor, Coelho, Réptil, Outro")
    while True:
        entrada_esp = input("Espécie do Animal: ").strip()
        chave = entrada_esp.lower()
        if chave in especies_validas:
            especie = especies_validas[chave]
            break
        print("Espécie inválida! Informe uma das opções aceitas (ex: Cão, Cao, Gato, Ave...).")

    raca = input("Raça (ex: Vira-lata, Labrador, Siamês): ").strip() or "SRD"

    print("\nSexo do Animal:")
    print("  [1] Fêmea (F)")
    print("  [2] Macho (M)")
    sexo = "F" if _ler_int_faixa("Opção de sexo: ", 1, 2) == 1 else "M"

    data_nasc = _ler_data("Data de Nascimento (AAAA-MM-DD, vazio se desconhecido): ", permite_vazio=True)
    peso = _ler_float("Peso em kg (ex: 8.5): ", minimo=0.01)

    sql_animal = """
        INSERT INTO animal (nome, especie, raca, sexo, data_de_nascimento, peso, id_cliente)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        RETURNING id_animal
    """
    cursor.execute(sql_animal, (nome, especie, raca, sexo, data_nasc, peso, id_cliente))
    id_animal = cursor.fetchone()[0]

    sql_prontuario = """
        INSERT INTO prontuario (nome, historico_saude, observacoes, id_animal)
        VALUES (?, 'Prontuário aberto no cadastro.', 'Primeiro registro.', ?)
    """
    cursor.execute(sql_prontuario, (f"Prontuário {nome}", id_animal))

    print(f"\nPet '{nome}' ({especie} - {raca}) cadastrado com sucesso (ID: {id_animal}) e prontuário criado!")
    return id_animal


# Agendar nova consulta
def novo_agendamento(cursor):
    print("\n-- Novo Agendamento de Consulta --")

    if _contar_registros(cursor, "animal") == 0:
        print("\n[Dependência não atendida] Cadastre primeiro um animal (Opção 5).")
        return
    if _contar_registros(cursor, "veterinario") == 0:
        print("\n[Dependência não atendida] Cadastre primeiro um veterinário (Opção 6).")
        return

    id_animal, nome_animal = selecionar_ou_buscar_animal(cursor)
    if not id_animal:
        print("Agendamento cancelado.")
        return

    id_veterinario, id_clinica, nome_vet = selecionar_veterinario(cursor)
    if not id_veterinario:
        print("Agendamento cancelado.")
        return

    data_atendimento = _ler_data("Data do Atendimento (AAAA-MM-DD): ", no_futuro=True)
    horario = _ler_horario("Horário da Consulta (HH:MM): ")
    motivo = input("Motivo da consulta (ex: Check-up, Vacinação, Coceira): ").strip() or "Consulta Geral"

    sql = """
        INSERT INTO consulta (data_de_atendimento, horario, status, motivo,
                              id_animal, id_veterinario, id_clinica)
        VALUES (?, ?, 'Agendada', ?, ?, ?, ?)
        RETURNING id_consulta
    """
    cursor.execute(sql, (data_atendimento, horario, motivo, id_animal, id_veterinario, id_clinica))
    id_consulta = cursor.fetchone()[0]
    print(f"\nConsulta #{id_consulta} para '{nome_animal}' agendada com {nome_vet} em {data_atendimento} às {horario}!")


# Registrar aplicacao de vacina
def registrar_vacina(cursor):
    print("\n-- Aplicação de Vacina --")

    if _contar_registros(cursor, "animal") == 0:
        print("\n[Dependência não atendida] Cadastre primeiro um animal (Opção 5).")
        return
    if _contar_registros(cursor, "veterinario") == 0:
        print("\n[Dependência não atendida] Cadastre primeiro um veterinário (Opção 6).")
        return

    id_animal, nome_animal = selecionar_ou_buscar_animal(cursor)
    if not id_animal:
        return

    id_veterinario, _, nome_vet = selecionar_veterinario(cursor)
    if not id_veterinario:
        return

    nome_vacina = input("Nome da Vacina (ex: Anti-Rabica, V10, V4): ").strip()
    while not nome_vacina:
        nome_vacina = input("Nome da vacina é obrigatório: ").strip()

    data_aplicacao = _ler_data("Data de Aplicação (AAAA-MM-DD) [Hoje se vazio]: ", permite_vazio=True)
    if not data_aplicacao:
        data_aplicacao = datetime.now().strftime("%Y-%m-%d")

    numero_da_dose = _ler_int_faixa("Número da dose (1 a 20): ", 1, 20)
    while True:
        proxima_dose = _ler_data(
            "Data da Próxima Dose (AAAA-MM-DD, vazio se esquema concluído): ",
            permite_vazio=True,
            no_futuro=True,
        )
        if proxima_dose and proxima_dose < data_aplicacao:
            print("A próxima dose não pode ser anterior à data de aplicação.")
            continue
        break

    observacoes = input("Observações (opcional): ").strip() or None

    sql = """
        INSERT INTO cartao_vacina (nome_vacina, data_aplicacao, numero_da_dose,
                                   proxima_dose, observacoes, id_animal, id_veterinario)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    cursor.execute(sql, (nome_vacina, data_aplicacao, numero_da_dose,
                         proxima_dose, observacoes, id_animal, id_veterinario))
    print(f"\nVacina '{nome_vacina}' (Dose {numero_da_dose}) aplicada em '{nome_animal}' por {nome_vet}!")
    print("O prontuário do animal foi atualizado automaticamente via Trigger do banco!")


# Listar agendamentos via view vw_agendamentos_resumo
def listar_agendamentos(cursor, id_clinica_ativa: int | None = None):
    if _contar_registros(cursor, "consulta") == 0:
        print("\n[Aviso] Nenhum agendamento/consulta cadastrado no sistema.")
        return

    print("\n" + "=" * 92)
    print("                         RESUMO DOS AGENDAMENTOS (VIEW)                         ")
    print("=" * 92)
    if id_clinica_ativa is not None:
        sql = """
            SELECT id_consulta, data_de_atendimento, horario, status, motivo,
                   diagnostico, animal, veterinario, clinica
            FROM vw_agendamentos_resumo
            WHERE id_clinica = ?
            ORDER BY data_de_atendimento DESC, horario DESC
        """
        cursor.execute(sql, (id_clinica_ativa,))
    else:
        sql = """
            SELECT id_consulta, data_de_atendimento, horario, status, motivo,
                   diagnostico, animal, veterinario, clinica
            FROM vw_agendamentos_resumo
            ORDER BY data_de_atendimento DESC, horario DESC
        """
        cursor.execute(sql)

    registros = cursor.fetchall()
    if not registros:
        print("Nenhum agendamento encontrado para a unidade selecionada.")
    for r in registros:
        hora_str = str(r[2])[:5] if r[2] else "--:--"
        print(
            f"ID #{r[0]:<3} | {r[1]} {hora_str} | [{r[3]:<9}] | Pet: {r[6]:<10} | "
            f"Vet: {r[7]:<22} | Unidade: {r[8]} | Motivo: {r[4]} | Diag: {r[5]}"
        )
    print("=" * 92)


# Listar prontuarios via view vw_prontuario_resumido
def listar_prontuarios(cursor):
    if _contar_registros(cursor, "prontuario") == 0:
        print("\n[Aviso] Nenhum prontuário cadastrado no sistema.")
        return

    print("\n" + "=" * 92)
    print("                         PRONTUÁRIOS CLÍNICOS (VIEW)                            ")
    print("=" * 92)
    cursor.execute("""
        SELECT id_prontuario, id_animal, nome, animal, especie, alergias, historico_saude, observacoes
        FROM vw_prontuario_resumido
        ORDER BY animal ASC
    """)
    for id_p, id_a, titulo, animal, esp, alerg, hist, obs in cursor.fetchall():
        print(f"Prontuário #{id_p} (Animal ID {id_a}: {animal} - {esp})")
        print(f"  Alergias   : {alerg}")
        print(f"  Histórico  : {hist}")
        print(f"  Observações: {obs}")
        print("-" * 92)


# Concluir consulta via procedure sp_concluir_consulta
def concluir_consulta(cursor):
    print("\n-- Concluir Consulta (Stored Procedure) --")
    listar_agendamentos(cursor)
    id_consulta = _ler_int_positivo("ID da consulta a concluir: ")
    diagnostico = input("Diagnóstico: ").strip()
    observacoes = input("Observações (opcional): ").strip() or None

    if not diagnostico:
        raise ValueError("O diagnóstico não pode ficar vazio.")

    cursor.execute("CALL sp_concluir_consulta(?, ?, ?)", (id_consulta, diagnostico, observacoes))
    print(f"\nConsulta #{id_consulta} concluída e prontuário atualizado com sucesso!")


# Atualizar status das vacinas de um animal
def atualizar_status_vacinas(cursor):
    print("\n-- Atualizar Status das Vacinas do Animal --")
    id_animal, nome_animal = selecionar_ou_buscar_animal(cursor)
    if not id_animal:
        return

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
    cursor.execute(sql, (id_animal,))
    if cursor.rowcount == 0:
        raise ValueError(f"Nenhuma vacina encontrada para o animal '{nome_animal}' (ID {id_animal}).")
    print(f"\n{cursor.rowcount} registro(s) de vacina de '{nome_animal}' atualizado(s) com sucesso!")


# Editar alergias e observacoes do prontuario
def atualizar_prontuario(cursor):
    print("\n-- Editar Prontuário Clínico --")
    id_animal, nome_animal = selecionar_ou_buscar_animal(cursor)
    if not id_animal:
        return

    alergias = input("Alergias conhecidas (vazio para limpar/nenhuma): ").strip() or None
    observacoes = input("Observações clínicas (vazio para manter atual): ").strip() or None

    sql = """
        UPDATE prontuario
        SET alergias    = ?,
            observacoes = COALESCE(?, observacoes)
        WHERE id_animal = ?
    """
    cursor.execute(sql, (alergias, observacoes, id_animal))
    if cursor.rowcount == 0:
        raise ValueError(f"Prontuário não encontrado para '{nome_animal}'.")
    print(f"\nProntuário de '{nome_animal}' atualizado com sucesso!")


# Editar peso e raca do animal
def atualizar_dados_animal(cursor):
    print("\n-- Editar Dados do Animal --")
    id_animal, nome_animal = selecionar_ou_buscar_animal(cursor)
    if not id_animal:
        return

    novo_peso = _ler_float("Novo peso em kg (ex: 13.2): ", minimo=0.01)
    nova_raca = input("Nova raça (vazio para manter atual): ").strip() or None

    sql = """
        UPDATE animal
        SET peso = ?,
            raca = COALESCE(?, raca)
        WHERE id_animal = ?
    """
    cursor.execute(sql, (novo_peso, nova_raca, id_animal))
    print(f"\nDados de '{nome_animal}' atualizados com sucesso!")


# Editar telefone e endereco do cliente
def atualizar_dados_cliente(cursor):
    print("\n-- Editar Dados do Tutor (Cliente) --")
    id_cliente, nome_cliente = selecionar_ou_buscar_cliente(cursor)
    if not id_cliente:
        return

    novo_telefone = input("Novo telefone (vazio para manter atual): ").strip() or None
    novo_endereco = input("Novo endereço (vazio para manter atual): ").strip() or None

    sql = """
        UPDATE cliente
        SET telefone = COALESCE(?, telefone),
            endereco = COALESCE(?, endereco)
        WHERE id_cliente = ?
    """
    cursor.execute(sql, (novo_telefone, novo_endereco, id_cliente))
    print(f"\nDados de '{nome_cliente}' atualizados com sucesso!")


# Editar telefone, especialidade e clinica do veterinario
def atualizar_dados_veterinario(cursor):
    print("\n-- Editar Dados do Veterinário --")
    id_vet, id_clinica_atual, nome_vet = selecionar_veterinario(cursor)
    if not id_vet:
        return

    novo_tel = input("Novo telefone (vazio para manter atual): ").strip() or None
    nova_esp = input("Nova especialidade (vazio para manter atual): ").strip() or None
    trocar_clinica = input("Deseja transferir para outra unidade? (s/n): ").strip().lower()
    novo_id_clinica = id_clinica_atual
    if trocar_clinica == "s":
        escolhida, _ = selecionar_clinica(cursor)
        if escolhida:
            novo_id_clinica = escolhida

    sql = """
        UPDATE veterinario
        SET telefone      = COALESCE(?, telefone),
            especialidade = COALESCE(?, especialidade),
            id_clinica    = ?
        WHERE id_veterinario = ?
    """
    cursor.execute(sql, (novo_tel, nova_esp, novo_id_clinica, id_vet))
    print(f"\nCadastro de '{nome_vet}' atualizado com sucesso!")


# Cancelar agendamento por ID
def cancelar_agendamento(cursor):
    print("\n-- Cancelar / Remover Agendamento --")
    listar_agendamentos(cursor)
    id_consulta = _ler_int_positivo("ID da consulta a remover: ")

    cursor.execute("DELETE FROM consulta WHERE id_consulta = ?", (id_consulta,))
    if cursor.rowcount == 0:
        raise ValueError(f"Consulta com ID {id_consulta} não encontrada.")
    print(f"\nAgendamento #{id_consulta} removido com sucesso!")


# Remover veterinario preservando consultas e vacinas
def remover_veterinario(cursor):
    print("\n-- Remover Veterinário (Preserva Histórico de Consultas e Vacinas) --")
    id_vet, _, nome_vet = selecionar_veterinario(cursor)
    if not id_vet:
        return

    confirmar = input(
        f"Confirma remover '{nome_vet}'? As consultas e vacinas dele serão MANTIDAS sem vínculo (s/n): "
    ).strip().lower()
    if confirmar != "s":
        print("Operação cancelada.")
        return

    cursor.execute("DELETE FROM veterinario WHERE id_veterinario = ?", (id_vet,))
    print(
        f"\nVeterinário '{nome_vet}' removido com sucesso! "
        "Todas as consultas e vacinas registradas anteriormente foram preservadas (id_veterinario = NULL)."
    )


# Remover animal
def remover_animal(cursor):
    print("\n-- Remover Animal --")
    id_animal, nome_animal = selecionar_ou_buscar_animal(cursor)
    if not id_animal:
        return

    confirmar = input(f"Confirma remover '{nome_animal}'? (s/n): ").strip().lower()
    if confirmar != "s":
        print("Operação cancelada.")
        return

    cursor.execute("DELETE FROM animal WHERE id_animal = ?", (id_animal,))
    print(f"\nAnimal '{nome_animal}' removido com sucesso!")


# Alternar role de acesso da sessao
def alternar_perfil_acesso(cursor) -> str:
    print("\n-- Perfil de Acesso (PostgreSQL ROLES) --")
    print("  [1] Padrão (Administrador da conexão)")
    print("  [2] role_atendente (Cadastros e agendamentos; sem DELETE em prontuário)")
    print("  [3] role_veterinario (Vacinas, prontuário e sp_concluir_consulta)")
    escolha = _ler_int_faixa("Escolha o perfil: ", 1, 3)

    if escolha == 1:
        cursor.execute("RESET ROLE")
        return "Administrador"
    if escolha == 2:
        cursor.execute("SET ROLE role_atendente")
        return "role_atendente"
    cursor.execute("SET ROLE role_veterinario")
    return "role_veterinario"


# Exibir menu principal
def menu_principal(clinica_ativa_nome: str, perfil_ativo: str) -> str:
    print("\n" + "=" * 62)
    print("   SISTEMA VETERINÁRIO - REDE PALMAS - TO (GESTÃO CLÍNICA)   ")
    print("=" * 62)
    print(f" Unidade ativa: {clinica_ativa_nome} | Perfil: {perfil_ativo}")
    print("-" * 62)
    print(" -- Atendimento e Views --")
    print("  [1]  Cadastrar Novo Agendamento (Consulta)")
    print("  [2]  Registrar Aplicação de Vacina (Dispara Trigger)")
    print("  [3]  Visualizar Resumo de Agendamentos (View)")
    print("  [4]  Visualizar Prontuários Clínicos (View)")
    print(" -- Cadastros (INSERT) --")
    print("  [5]  Cadastrar Novo Animal (Pet) + Prontuário")
    print("  [6]  Cadastrar Veterinário")
    print("  [7]  Cadastrar Novo Tutor (Cliente)")
    print("  [8]  Cadastrar Nova Clínica")
    print(" -- Atualizações e Automação (UPDATE / PROCEDURE) --")
    print("  [9]  Concluir Consulta (CALL sp_concluir_consulta)")
    print("  [10] Atualizar Status das Vacinas do Animal (CASE WHEN)")
    print("  [11] Editar Prontuário Clínico")
    print("  [12] Editar Dados do Animal")
    print("  [13] Editar Dados do Tutor (Cliente)")
    print("  [14] Editar Dados do Veterinário")
    print(" -- Exclusões Seguras (DELETE / SET NULL / RESTRICT) --")
    print("  [15] Cancelar / Remover Agendamento")
    print("  [16] Remover Veterinário (Preserva Consultas)")
    print("  [17] Remover Animal (Bloqueado se tiver Consultas)")
    print(" -- Contexto da Sessão --")
    print("  [18] Selecionar Unidade Ativa (Palmas - TO)")
    print("  [19] Trocar Perfil de Acesso (ROLE)")
    print("  [0]  Sair")
    print("=" * 62)
    return input("Escolha uma opção: ").strip()


# Loop principal da aplicacao
def main():
    try:
        conn = get_connection()
    except (ConnectionError, ValueError) as erro:
        print(f"Erro ao conectar ao banco de dados: {erro}")
        return

    cursor = conn.cursor()
    id_clinica_ativa: int | None = None
    clinica_ativa_nome = "Todas as Unidades"
    perfil_ativo = "Administrador"

    opcoes_escrita = {
        "1": novo_agendamento,
        "2": registrar_vacina,
        "5": cadastrar_animal,
        "6": cadastrar_veterinario,
        "7": cadastrar_cliente,
        "8": cadastrar_clinica,
        "9": concluir_consulta,
        "10": atualizar_status_vacinas,
        "11": atualizar_prontuario,
        "12": atualizar_dados_animal,
        "13": atualizar_dados_cliente,
        "14": atualizar_dados_veterinario,
        "15": cancelar_agendamento,
        "16": remover_veterinario,
        "17": remover_animal,
    }

    try:
        while True:
            opcao = menu_principal(clinica_ativa_nome, perfil_ativo)

            if opcao in opcoes_escrita:
                try:
                    opcoes_escrita[opcao](cursor)
                    conn.commit()
                except (ValueError, pyodbc.Error) as erro:
                    conn.rollback()
                    print(f"\nNão foi possível concluir a operação: {erro}")
            elif opcao == "3":
                try:
                    listar_agendamentos(cursor, id_clinica_ativa=id_clinica_ativa)
                except pyodbc.Error as erro:
                    conn.rollback()
                    print(f"\nErro ao consultar agendamentos: {erro}")
            elif opcao == "4":
                try:
                    listar_prontuarios(cursor)
                except pyodbc.Error as erro:
                    conn.rollback()
                    print(f"\nErro ao consultar prontuários: {erro}")
            elif opcao == "18":
                escolhida_id, escolhida_nome = selecionar_clinica(cursor, permitir_todas=True)
                if escolhida_nome != "__CANCEL__" and escolhida_nome is not None:
                    id_clinica_ativa = escolhida_id
                    clinica_ativa_nome = escolhida_nome
            elif opcao == "19":
                try:
                    perfil_ativo = alternar_perfil_acesso(cursor)
                    conn.commit()
                    print(f"\nPerfil alterado para: {perfil_ativo}")
                except pyodbc.Error as erro:
                    conn.rollback()
                    print(f"\nNão foi possível alternar o perfil: {erro}")
            elif opcao in ("0", "sair", "exit"):
                print("\nEncerrando o sistema...")
                break
            else:
                print("Opção inválida! Tente novamente.")
    except (KeyboardInterrupt, EOFError):
        print("\n\nOperação interrompida pelo usuário. Encerrando...")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
