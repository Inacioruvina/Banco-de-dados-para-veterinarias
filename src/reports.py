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

    while True:
        print("\n" + "=" * 30)
        print("<<< MENU >>>")
        print("=" * 30)
        print("[1] Buscar animais por peso")
        print("[2] Listar consultas por veterinario")
        print("[3] Relatorio de consultas por clinica")
        print("[4] Buscar animais vacinados")
        print("[5] Lista unificada de contatos")
        print("[6] Buscar animais por faixa de peso")
        print("[7] Relatorio de peso total por cliente")
        print("[8] Lista de especies distintas atendidas")
        print("[9] Buscar animais por nome")
        print("[10] Resumo de peso por especie")
        print("[0] Sair")
        print("=" * 30)

        opcao = input("Digite a opcao: ").strip()

        match opcao:
            case "1":
                peso = _ler_float("Digite o valor do peso minimo: ")
                resultados = operations.buscar_animais_por_peso(conexao, peso)

                if not resultados:
                    print(f"Nenhum animal com peso maior que {peso} kg foi encontrado.")
                else:
                    for linha in resultados:
                        nome, especie, raca, peso = linha
                        print(
                            f"Nome: {nome} | Especie: {especie} | "
                            f"Raca: {raca} | Peso: {p}kg"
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
                resultados = operations.find_vaccined_animals(conexao, nome_vacina)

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

            case "0":
                print("\nEncerrando o sistema...")
                conexao.close()
                break

            case _:
                print("\nOpcao invalida! Tente novamente")


if __name__ == "__main__":
    main()