# ----------------------------------------------------------------------------------------
# reports.py  |  Menu interativo de relatórios (DQL)
# Execução:  python src/reports.py   OU   cd src && python reports.py
# ----------------------------------------------------------------------------------------

import sys
from pathlib import Path

# ── Normalização de imports ────────────────────────────────────────────
# Garante que 'src/' está no sys.path para que 'connection' e 'operations'
# sejam encontrados independentemente de onde o script for chamado.
_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from connection import get_connection  # noqa: E402
import operations  # noqa: E402


def _ler_float(mensagem: str) -> float:
    """Lê um float do teclado com tratamento de ValueError."""
    while True:
        try:
            return float(input(mensagem))
        except ValueError:
            print("Entrada invalida! Digite um numero valido.")


def _ler_int(mensagem: str) -> int:
    """Lê um inteiro do teclado com tratamento de ValueError."""
    while True:
        try:
            return int(input(mensagem))
        except ValueError:
            print("Entrada invalida! Digite um numero inteiro valido.")


def main():
    try:
        conexao = get_connection()
    except (ConnectionError, ValueError) as erro:
        print(f"Erro ao conectar ao banco de dados: {erro}")
        return

    try:
        while True:
            print("\n" + "=" * 54)
            print("<<< MENU DE RELATORIOS >>>")
            print("=" * 54)
            print("[1]  Buscar animais por peso")
            print("[2]  Listar consultas por veterinario")
            print("[3]  Relatorio de consultas por clinica")
            print("[4]  Buscar animais vacinados")
            print("[5]  Lista unificada de contatos")
            print("[6]  Buscar animais por faixa de peso")
            print("[7]  Relatorio de peso total por cliente")
            print("[8]  Lista de especies distintas atendidas")
            print("[9]  Buscar animais por nome")
            print("[10] Resumo de peso por especie")
            print("--- Consultas Avancadas (Integrante 3) ---")
            print("[11] Animais com consulta e vacina (INTERSECT)")
            print("[12] Animais com consulta sem vacina (EXCEPT)")
            print("[13] Animais sem consulta (NOT IN)")
            print("[14] Animais acima do peso da especie (ALL / SOME)")
            print("[15] Clientes com animal vacinado (EXISTS)")
            print("[16] Animais sem vacina (NOT EXISTS)")
            print("[17] Clientes com especies unicas (equivalente UNIQUE)")
            print("[18] Comparativo peso vs media geral (Escalar + CAST)")
            print("[19] Resumo por tutor (Subconsulta no FROM)")
            print("[20] Resumo de atendimentos (WITH / CTE)")
            print("[21] Calendario de reforcos (WITH RECURSIVE)")
            print("[22] Ranking e faixas de peso (RANK + NTILE)")
            print("[23] OLAP consultas clinica/especie (ROLLUP + GROUPING)")
            print("[24] OLAP animais especie/sexo (CUBE + GROUPING)")
            print("[25] Ficha resumida de animal por ID (fetchone)")
            print("[0]  Sair")
            print("=" * 54)

            opcao = input("Digite a opcao: ").strip()

            match opcao:
                case "1":
                    peso = _ler_float("Digite o valor do peso minimo: ")
                    resultados = operations.buscar_animais_por_peso(conexao, peso)

                    if not resultados:
                        print(f"Nenhum animal com peso maior que {peso} kg foi encontrado.")
                    else:
                        for linha in resultados:
                            nome, especie, raca, peso_val = linha
                            print(
                                f"Nome: {nome} | Especie: {especie} | "
                                f"Raca: {raca} | Peso: {peso_val}kg"
                            )

                case "2":
                    id_veterinario = _ler_int(
                        "Digite o ID do Veterinario que realizou a consulta: "
                    )
                    resultados = operations.list_by_vet(conexao, id_veterinario)

                    if not resultados:
                        print(f"Veterinario com ID {id_veterinario} sem consultas encontradas.")
                    else:
                        for linha in resultados:
                            data_de_atendimento, motivo_onsulta, diagnostico, nome_animal = linha
                            print("-" * 30)
                            print(f"Data de atendimento: {data_de_atendimento}")
                            print(f"Motivo da consulta: {motivo_onsulta}")
                            print(f"Diagnostico: {diagnostico}")
                            print(f"Nome do animal: {nome_animal}")

                case "3":
                    resultados = operations.consultas_por_clinica(conexao)

                    if not resultados:
                        print("Sem informacoes de clinicas")
                    else:
                        for linha in resultados:
                            id_clinica, nome_clinica, total_consultas = linha
                            print("-" * 30)
                            print(f"Id da clinica: {id_clinica}")
                            print(f"Nome da clinica: {nome_clinica}")
                            print(f"Total de consultas: {total_consultas}")

                case "4":
                    nome_vacina = input("Digite o nome da vacina: ").strip()
                    resultados = operations.find_vaccinated_animals(conexao, nome_vacina)

                    if not resultados:
                        print("Sem animais com essa vacina")
                    else:
                        for linha in resultados:
                            nome, especie = linha
                            print("-" * 30)
                            print(f"Nome do animal: {nome}")
                            print(f"Especie do animal: {especie}")

                case "5":
                    resultados = operations.unified_contact_list(conexao)

                    if not resultados:
                        print("Sem lista de contatos")
                    else:
                        for linha in resultados:
                            nome, telefone = linha
                            print("-" * 30)
                            print(f"Nome: {nome}")
                            print(f"Telefone: {telefone}")

                case "6":
                    peso_min = _ler_float("Digite o peso minimo (kg): ")
                    peso_max = _ler_float("Digite o peso maximo (kg): ")

                    resultados = operations.buscar_animais_faixa_peso(
                        conexao, peso_min, peso_max
                    )

                    if not resultados:
                        print(
                            f"Nenhum animal encontrado na faixa de "
                            f"{peso_min} a {peso_max} kg."
                        )
                    else:
                        for linha in resultados:
                            nome, especie, peso = linha
                            print(f"Nome: {nome} | Especie: {especie} | Peso: {peso}kg")

                case "7":
                    resultados = operations.peso_total_por_cliente(conexao)

                    if not resultados:
                        print("Nenhum registro encontrado.")
                    else:
                        for linha in resultados:
                            cliente, peso_total = linha
                            print(
                                f"Cliente: {cliente} | "
                                f"Peso Total Acumulado: {peso_total}kg"
                            )

                case "8":
                    resultados = operations.listar_especies_atendidas(conexao)

                    if not resultados:
                        print("Nenhuma especie encontrada.")
                    else:
                        for linha in resultados:
                            (especie,) = linha
                            print(f"Especie: {especie}")

                case "9":
                    trecho_nome = input("Digite parte do nome do animal: ").strip()
                    if not trecho_nome:
                        print("Digite pelo menos um caractere.")
                        continue

                    resultados = operations.buscar_animais_por_nome(conexao, trecho_nome)

                    if not resultados:
                        print("Nenhum animal encontrado.")

                    for nome, especie, peso in resultados:
                        peso_exibido = f"{peso} kg" if peso is not None else "nao informado"
                        print(f"Nome: {nome} | Especie: {especie} | Peso: {peso_exibido}")

                case "10":
                    peso_min = _ler_float("Digite o peso minimo (kg): ")
                    peso_max = _ler_float("Digite o peso maximo (kg): ")
                    minimo_animais = _ler_int("Digite o minimo de animais por especie: ")

                    if not (0 <= peso_min <= peso_max < float("inf")) or minimo_animais < 1:
                        print("Informe uma faixa de peso valida e pelo menos 1 animal.")
                        continue

                    resultados = operations.resumo_peso_por_especie(
                        conexao, peso_min, peso_max, minimo_animais
                    )

                    if not resultados:
                        print("Nenhuma especie atende aos filtros informados.")

                    for especie, total, menor, maior, media in resultados:
                        print(
                            f"Especie: {especie} | Animais: {total} | "
                            f"Menor: {menor:.2f} kg | Maior: {maior:.2f} kg | "
                            f"Media: {media:.2f} kg"
                        )

                case "11":
                    resultados = operations.animais_consulta_e_vacina(conexao)
                    if not resultados:
                        print("Nenhum animal com consulta e vacina simultaneamente.")
                    else:
                        for id_a, nome, especie in resultados:
                            print(f"ID {id_a} | {nome} ({especie})")

                case "12":
                    resultados = operations.animais_consulta_sem_vacina(conexao)
                    if not resultados:
                        print("Nenhum animal com consulta e sem vacina.")
                    else:
                        for id_a, nome, especie in resultados:
                            print(f"ID {id_a} | {nome} ({especie})")

                case "13":
                    resultados = operations.animais_sem_consulta_not_in(conexao)
                    if not resultados:
                        print("Todos os animais ja possuem consulta.")
                    else:
                        for id_a, nome, especie in resultados:
                            print(f"ID {id_a} | {nome} ({especie})")

                case "14":
                    especie = input("Especie de referencia (ex: Gato, Cao): ").strip()
                    modo = input("Modo (ALL ou SOME) [ALL]: ").strip().upper() or "ALL"
                    try:
                        resultados = operations.animais_acima_peso_especie(conexao, especie, modo)
                    except ValueError as erro:
                        print(erro)
                        continue
                    if not resultados:
                        print("Nenhum animal atende ao criterio.")
                    else:
                        for nome, esp, peso in resultados:
                            print(f"Nome: {nome} | Especie: {esp} | Peso: {peso}kg")

                case "15":
                    resultados = operations.clientes_com_animal_vacinado_exists(conexao)
                    if not resultados:
                        print("Nenhum cliente com animal vacinado.")
                    else:
                        for id_c, nome, telefone in resultados:
                            print(f"ID {id_c} | {nome} | Tel: {telefone or 'N/A'}")

                case "16":
                    resultados = operations.animais_sem_vacina_not_exists(conexao)
                    if not resultados:
                        print("Todos os animais possuem vacina registrada.")
                    else:
                        for id_a, nome, especie in resultados:
                            print(f"ID {id_a} | {nome} ({especie})")

                case "17":
                    resultados = operations.clientes_com_especies_unicas(conexao)
                    if not resultados:
                        print("Nenhum cliente encontrado.")
                    else:
                        for id_c, nome in resultados:
                            print(f"ID {id_c} | {nome}")

                case "18":
                    resultados = operations.comparativo_peso_media_escalar(conexao)
                    if not resultados:
                        print("Nenhum animal cadastrado.")
                    else:
                        for nome, esp, peso, media, dif in resultados:
                            print(
                                f"{nome} ({esp}) | Peso: {peso}kg | "
                                f"Media geral: {media}kg | Diferenca: {dif:+}kg"
                            )

                case "19":
                    minimo = _ler_int("Minimo de animais por tutor [ex: 1]: ")
                    resultados = operations.resumo_animais_por_tutor_from(conexao, minimo)
                    if not resultados:
                        print("Nenhum tutor atende ao minimo informado.")
                    else:
                        for tutor, qtd, peso_medio in resultados:
                            print(f"Tutor: {tutor} | Animais: {qtd} | Peso medio: {peso_medio}kg")

                case "20":
                    resultados = operations.resumo_atendimentos_cte(conexao)
                    if not resultados:
                        print("Nenhum animal cadastrado.")
                    else:
                        for id_a, nome, esp, tot_c, tot_v in resultados:
                            print(
                                f"ID {id_a} | {nome} ({esp}) | "
                                f"Consultas: {tot_c} | Vacinas: {tot_v}"
                            )

                case "21":
                    id_str = input("ID do animal (vazio para todos): ").strip()
                    id_animal = None
                    if id_str:
                        try:
                            id_animal = int(id_str)
                        except ValueError:
                            print("ID invalido!")
                            continue
                    qtd = _ler_int("Quantidade de reforcos por vacina (ex: 3): ")
                    try:
                        resultados = operations.calendario_reforcos_recursivo(
                            conexao, id_animal=id_animal, qtd_reforcos=qtd
                        )
                    except ValueError as erro:
                        print(erro)
                        continue
                    if not resultados:
                        print("Nenhuma proxima dose encontrada para projetar.")
                    else:
                        for id_a, nome, vacina, n_ref, data_prev in resultados:
                            print(
                                f"ID {id_a} | {nome} | {vacina} | "
                                f"Reforco #{n_ref}: {data_prev}"
                            )

                case "22":
                    resultados = operations.ranking_e_faixas_peso(conexao)
                    if not resultados:
                        print("Nenhum animal cadastrado.")
                    else:
                        for nome, esp, peso, rk, faixa in resultados:
                            print(
                                f"{esp} | Rank #{rk} | {nome} ({peso}kg) | "
                                f"Faixa NTILE(3): {faixa}"
                            )

                case "23":
                    resultados = operations.olap_consultas_rollup(conexao)
                    if not resultados:
                        print("Sem dados para ROLLUP.")
                    else:
                        for clinica, esp, grp_c, grp_e, total in resultados:
                            print(
                                f"{clinica:<24} | {esp:<18} | "
                                f"GRP=({grp_c},{grp_e}) | Consultas: {total}"
                            )

                case "24":
                    resultados = operations.olap_animais_cube(conexao)
                    if not resultados:
                        print("Sem dados para CUBE.")
                    else:
                        for esp, sexo, grp_e, grp_s, total, media, soma in resultados:
                            print(
                                f"{esp:<18} | {sexo:<15} | GRP=({grp_e},{grp_s}) | "
                                f"Qtd: {total} | Media: {media}kg | Soma: {soma}kg"
                            )

                case "25":
                    id_animal = _ler_int("Digite o ID do animal: ")
                    linha = operations.buscar_resumo_animal_por_id(conexao, id_animal)
                    if not linha:
                        print(f"Animal ID {id_animal} nao encontrado.")
                    else:
                        id_a, nome, esp, raca, peso, tot_c, tot_v = linha
                        print(
                            f"ID {id_a} | {nome} ({esp} - {raca}) | Peso: {peso}kg | "
                            f"Consultas: {tot_c} | Vacinas: {tot_v}"
                        )

                case "0":
                    print("\nEncerrando o sistema...")
                    break

                case _:
                    print("\nOpcao invalida! Tente novamente")
    except (KeyboardInterrupt, EOFError):
        print("\nOperacao interrompida. Encerrando...")
    finally:
        conexao.close()


if __name__ == "__main__":
    main()