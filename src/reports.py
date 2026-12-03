# reports.py - Menu de relatorios (DQL)

import sys
from pathlib import Path

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import pyodbc  # noqa: E402
from connection import get_connection  # noqa: E402
import operations  # noqa: E402


# Ler numero decimal
def _ler_float(mensagem: str) -> float:
    while True:
        try:
            return float(input(mensagem).strip().replace(",", "."))
        except ValueError:
            print("Entrada invalida! Digite um numero valido.")


# Ler numero inteiro
def _ler_int(mensagem: str) -> int:
    while True:
        try:
            return int(input(mensagem).strip())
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
            id_veterinario = _ler_int("Digite o ID do Veterinario: ")
            resultados = operations.list_by_vet(conexao, id_veterinario)
            if not resultados:
                print(f"Veterinario com ID {id_veterinario} sem consultas encontradas.")
            else:
                for data_at, motivo_consulta, diagnostico, nome_animal in resultados:
                    print("-" * 40)
                    print(f"Data: {data_at} | Animal: {nome_animal}")
                    print(f"Motivo: {motivo_consulta} | Diagnostico: {diagnostico}")

        case "3":
            resultados = operations.consultas_por_clinica(conexao)
            for id_clinica, nome_clinica, total_consultas in resultados:
                print(f"ID {id_clinica} | {nome_clinica:<28} | Consultas: {total_consultas}")

        case "4":
            nome_vacina = input("Digite o nome da vacina (ex: Anti-Rabica): ").strip()
            resultados = operations.find_vaccinated_animals(conexao, nome_vacina)
            if not resultados:
                print("Nenhum animal encontrado com essa vacina.")
            else:
                for nome, especie in resultados:
                    print(f"Animal: {nome} ({especie})")

        case "5":
            resultados = operations.unified_contact_list(conexao)
            for nome, telefone, origem in resultados:
                print(f"[{origem:<11}] {nome:<24} | Tel: {telefone or 'N/A'}")

        case "6":
            peso_min = _ler_float("Peso minimo (kg): ")
            peso_max = _ler_float("Peso maximo (kg): ")
            resultados = operations.buscar_animais_faixa_peso(conexao, peso_min, peso_max)
            if not resultados:
                print(f"Nenhum animal encontrado entre {peso_min} e {peso_max} kg.")
            else:
                for nome, especie, peso in resultados:
                    print(f"Nome: {nome} | Especie: {especie} | Peso: {_fmt_num(peso, 2, 'kg')}")

        case "7":
            resultados = operations.peso_total_por_cliente(conexao)
            for cliente, peso_total in resultados:
                print(f"Cliente: {cliente:<24} | Peso Total Acumulado: {_fmt_num(peso_total, 2, 'kg')}")

        case "8":
            resultados = operations.listar_especies_atendidas(conexao)
            for (especie,) in resultados:
                print(f"Especie atendida: {especie}")

        case "9":
            trecho = input("Digite parte do nome do animal: ").strip()
            if not trecho:
                print("Digite pelo menos um caractere.")
                return True
            resultados = operations.buscar_animais_por_nome(conexao, trecho)
            if not resultados:
                print("Nenhum animal encontrado.")
            for nome, especie, peso in resultados:
                print(f"Nome: {nome} | Especie: {especie} | Peso: {_fmt_num(peso, 2, ' kg')}")

        case "10":
            peso_min = _ler_float("Peso minimo (kg): ")
            peso_max = _ler_float("Peso maximo (kg): ")
            minimo_animais = _ler_int("Minimo de animais por especie: ")
            if not (0 <= peso_min <= peso_max) or minimo_animais < 1:
                print("Informe uma faixa de peso valida e pelo menos 1 animal.")
                return True
            resultados = operations.resumo_peso_por_especie(conexao, peso_min, peso_max, minimo_animais)
            if not resultados:
                print("Nenhuma especie atende aos filtros informados.")
            for especie, total, menor, maior, media in resultados:
                print(
                    f"Especie: {especie} | Animais: {total} | "
                    f"Menor: {_fmt_num(menor, 2, ' kg')} | Maior: {_fmt_num(maior, 2, ' kg')} | "
                    f"Media: {_fmt_num(media, 2, ' kg')}"
                )

        case "11":
            resultados = operations.animais_consulta_e_vacina(conexao)
            for id_a, nome, especie in resultados:
                print(f"ID {id_a} | {nome} ({especie})")

        case "12":
            resultados = operations.animais_consulta_sem_vacina(conexao)
            for id_a, nome, especie in resultados:
                print(f"ID {id_a} | {nome} ({especie})")

        case "13":
            resultados = operations.animais_sem_consulta_not_in(conexao)
            for id_a, nome, especie in resultados:
                print(f"ID {id_a} | {nome} ({especie})")

        case "14":
            especie = input("Especie de referencia (ex: Gato, Cão ou Cao): ").strip()
            modo = input("Modo (ALL ou SOME) [ALL]: ").strip().upper() or "ALL"
            resultados = operations.animais_acima_peso_especie(conexao, especie, modo)
            if not resultados:
                print("Nenhum animal atende ao criterio.")
            for nome, esp, peso in resultados:
                print(f"Nome: {nome} | Especie: {esp} | Peso: {_fmt_num(peso, 2, 'kg')}")

        case "15":
            resultados = operations.clientes_com_animal_vacinado_exists(conexao)
            for id_c, nome, telefone in resultados:
                print(f"ID {id_c} | {nome} | Tel: {telefone or 'N/A'}")

        case "16":
            resultados = operations.animais_sem_vacina_not_exists(conexao)
            for id_a, nome, especie in resultados:
                print(f"ID {id_a} | {nome} ({especie})")

        case "17":
            resultados = operations.clientes_com_especies_unicas(conexao)
            for id_c, nome in resultados:
                print(f"ID {id_c} | {nome}")

        case "18":
            resultados = operations.comparativo_peso_media_escalar(conexao)
            for nome, esp, peso, media, dif in resultados:
                dif_str = f"{dif:+.2f}kg" if dif is not None else "N/A"
                print(f"{nome} ({esp}) | Peso: {_fmt_num(peso, 2, 'kg')} | Media geral: {_fmt_num(media, 2, 'kg')} | Diferenca: {dif_str}")

        case "19":
            minimo = _ler_int("Minimo de animais por tutor [ex: 1]: ")
            resultados = operations.resumo_animais_por_tutor_from(conexao, minimo)
            for tutor, qtd, peso_medio in resultados:
                print(f"Tutor: {tutor} | Animais: {qtd} | Peso medio: {_fmt_num(peso_medio, 2, 'kg')}")

        case "20":
            resultados = operations.resumo_atendimentos_cte(conexao)
            for id_a, nome, esp, tot_c, tot_v in resultados:
                print(f"ID {id_a} | {nome} ({esp}) | Consultas: {tot_c} | Vacinas: {tot_v}")

        case "21":
            id_str = input("ID do animal (vazio para todos): ").strip()
            id_animal = int(id_str) if id_str else None
            qtd = _ler_int("Quantidade de reforcos por vacina (ex: 3): ")
            resultados = operations.calendario_reforcos_recursivo(conexao, id_animal=id_animal, qtd_reforcos=qtd)
            for id_a, nome, vacina, n_ref, data_prev in resultados:
                print(f"ID {id_a} | {nome} | {vacina} | Reforco #{n_ref}: {data_prev}")

        case "22":
            resultados = operations.ranking_e_faixas_peso(conexao)
            for nome, esp, peso, rk, faixa in resultados:
                print(f"{esp:<6} | Rank #{rk} | {nome:<10} ({_fmt_num(peso, 2, 'kg')}) | Faixa NTILE(3): {faixa}")

        case "23":
            resultados = operations.olap_consultas_rollup(conexao)
            for clinica, esp, grp_c, grp_e, total in resultados:
                print(f"{clinica:<26} | {esp:<18} | GRP=({grp_c},{grp_e}) | Consultas: {total}")

        case "24":
            resultados = operations.olap_animais_cube(conexao)
            for esp, sexo, grp_e, grp_s, total, media, soma in resultados:
                print(
                    f"{esp:<18} | {sexo:<15} | GRP=({grp_e},{grp_s}) | "
                    f"Qtd: {total} | Media: {_fmt_num(media, 2, 'kg')} | Soma: {_fmt_num(soma, 2, 'kg')}"
                )

        case "25":
            id_animal = _ler_int("Digite o ID do animal: ")
            linha = operations.buscar_resumo_animal_por_id(conexao, id_animal)
            if not linha:
                print(f"Animal ID {id_animal} nao encontrado.")
            else:
                id_a, nome, esp, raca, peso, tot_c, tot_v = linha
                print(f"ID {id_a} | {nome} ({esp} - {raca}) | Peso: {_fmt_num(peso, 2, 'kg')} | Consultas: {tot_c} | Vacinas: {tot_v}")

        case "26":
            resultados = operations.listar_atendimentos_completos(conexao)
            for id_c, data_at, hora, status, diag, animal, vet, clinica in resultados:
                hora_s = str(hora)[:5] if hora else "--:--"
                print(f"#{id_c} | {data_at} {hora_s} | [{status}] {animal} | Vet: {vet} | Clinica: {clinica} | Diag: {diag}")

        case "27":
            resultados = operations.listar_animais_com_ou_sem_consultas(conexao)
            for animal, esp, data_at, motivo in resultados:
                print(f"{animal:<10} ({esp}) | Data: {data_at or 'Nunca consultou'} | Motivo: {motivo}")

        case "28":
            resultados = operations.listar_animais_prontuario_natural_join(conexao)
            for id_a, animal, esp, hist, alerg in resultados:
                print(f"ID {id_a} | {animal} ({esp}) | Alergias: {alerg} | Historico: {hist}")

        case "29":
            prefixo = input("Prefixo do nome (ex: L): ").strip() or "L"
            resultados = operations.buscar_animais_por_prefixo_like(conexao, prefixo)
            for nome, esp, raca in resultados:
                print(f"{nome} ({esp} - {raca or 'SRD'})")

        case "30":
            resultados = operations.peso_medio_por_especie(conexao)
            for esp, media in resultados:
                print(f"Especie: {esp:<10} | Peso medio: {_fmt_num(media, 2, 'kg')}")

        case "31":
            resultados = operations.listar_animais_ordenacao_composta(conexao)
            for nome, esp, peso in resultados:
                print(f"Peso: {_fmt_num(peso, 2, 'kg'):<10} | Nome: {nome} ({esp})")

        case "32":
            minimo = _ler_int("Exibir especies com mais de quantos animais? [ex: 2]: ")
            resultados = operations.especies_com_minimo_animais(conexao, minimo)
            for esp, total, media in resultados:
                print(f"Especie: {esp} | Total: {total} | Peso medio: {_fmt_num(media, 2, 'kg')}")

        case "33":
            resultados = operations.listar_todas_especies_all(conexao)
            print("Todas as especies (SELECT ALL):", ", ".join(r[0] for r in resultados))

        case "34":
            i1 = input("Inicial 1 [L]: ").strip() or "L"
            i2 = input("Inicial 2 [T]: ").strip() or "T"
            pmin = _ler_float("Peso minimo [5]: ")
            exc = input("Excluir especie [Ave]: ").strip() or "Ave"
            resultados = operations.filtrar_animais_composto(conexao, i1, i2, pmin, exc)
            for nome, esp, peso in resultados:
                print(f"{nome} ({esp}) | Peso: {_fmt_num(peso, 2, 'kg')}")

        case "35":
            modo = input("Listar [1] Com alergia (IS NOT NULL) ou [2] Sem alergia (IS NULL)? ").strip()
            resultados = operations.listar_prontuarios_por_alergia(conexao, com_alergia=(modo != "2"))
            for animal, alergia in resultados:
                print(f"Animal: {animal:<12} | Alergias: {alergia or 'Nenhuma (NULL)'}")

        case "36":
            tipo = input("Tipo de JOIN (INNER, LEFT, RIGHT, FULL) [LEFT]: ").strip().upper() or "LEFT"
            d_ini = input("Data inicial (AAAA-MM-DD) [2025-05-01]: ").strip() or "2025-05-01"
            d_fim = input("Data final   (AAAA-MM-DD) [2025-05-31]: ").strip() or "2025-05-31"
            resultados = operations.comparar_joins_clinica_consulta(conexao, tipo, d_ini, d_fim)
            for clinica, id_c, data_at in resultados:
                print(f"Clinica: {clinica or 'NULL':<26} | Consulta: {id_c or 'NULL'} | Data: {data_at or 'NULL'}")

        case "37":
            resultados = operations.combinar_clinicas_veterinarios_cross_join(conexao)
            for clinica, vet in resultados:
                print(f"{clinica:<26} x {vet}")

        case "38":
            resultados = operations.listar_prontuarios_resumidos(conexao)
            for id_p, id_a, titulo, animal, esp, alerg, hist, obs in resultados:
                print(f"Prontuario #{id_p} | {animal} ({esp}) | Alergias: {alerg} | Historico: {hist}")

        case "39":
            print("\n-- Constraints CHECK (pg_constraint) --")
            for nome, tabela, defn in operations.listar_constraints_check(conexao):
                print(f"{tabela:<15} | {nome:<26} | {defn}")
            print("\n-- Triggers ativos (pg_trigger) --")
            for tg, tabela, func in operations.listar_triggers_banco(conexao):
                print(f"{tabela:<15} | {tg:<32} -> {func}()")

        case "40":
            padrao = input("Padrao CRMV com coringa '_' [CRMV-TO ____]: ").strip() or "CRMV-TO ____"
            resultados = operations.buscar_veterinarios_padrao_crmv(conexao, padrao)
            for vet_up, esp_low, crmv, uf, tel, tam in resultados:
                print(f"{vet_up} (len={tam}) | {esp_low} | {crmv} (UF={uf}) | Tel: {tel}")

        case "41":
            resultados = operations.relatorio_idade_animais(conexao)
            for nome, esp, nasc, anos, meses in resultados:
                print(f"{nome:<10} ({esp}) | Nasc: {nasc} | Idade: {anos} ano(s) e {meses} mes(es)")

        case "42":
            resultados = operations.relatorio_consultas_por_mes(conexao)
            for mes, ano, clinica, total, geracao in resultados:
                print(f"{mes} ({ano}) | {clinica:<26} | Consultas: {total} (gerado em {geracao})")

        case "43":
            resultados = operations.carteira_vacinal_consolidada(conexao)
            for id_a, animal, txt, arr in resultados:
                print(f"ID {id_a} | {animal:<10} | Vacinas: {txt} | Array: {arr}")

        case "44":
            resultados = operations.historico_consultas_janela_avancada(conexao)
            for animal, data_at, vet, ord_c, drk, ant, prox in resultados:
                print(
                    f"{animal:<8} | #{ord_c} em {data_at} | Vet: {vet} | "
                    f"DenseRankPeso={drk} | Anterior={ant or '-'} | Proxima={prox or '-'}"
                )

        case "45":
            resultados = operations.proximos_eventos_animais_extremos(conexao)
            for animal, peso, teto, piso, ult_c, prox_v, dist in resultados:
                print(
                    f"{animal:<8} | Peso: {_fmt_num(peso, 2, 'kg')} (Teto25={teto}, Piso5={piso}) | "
                    f"UltConsulta={ult_c or '-'} | ProxVacina={prox_v or '-'} | MaisDistante={dist or '-'}"
                )

        case "0":
            print("\nEncerrando o modulo de relatorios...")
            return False

        case _:
            print("\nOpcao invalida! Tente novamente.")

    return True


# Menu principal de relatorios
def main():
    try:
        conexao = get_connection()
    except (ConnectionError, ValueError) as erro:
        print(f"Erro ao conectar ao banco de dados: {erro}")
        return

    try:
        while True:
            print("\n" + "=" * 62)
            print("<<< MENU DE RELATORIOS E AUDITORIA (PALMAS - TO) >>>")
            print("=" * 62)
            print(" -- Consultas Basicas e Agregacoes --")
            print(" [1]  Animais por peso minimo          [2]  Consultas por veterinario")
            print(" [3]  Consultas por clinica (COUNT)    [4]  Animais vacinados (IN)")
            print(" [5]  Contatos unificados (UNION)      [6]  Faixa de peso (BETWEEN)")
            print(" [7]  Peso total por cliente (SUM)     [8]  Especies atendidas (DISTINCT)")
            print(" [9]  Buscar por nome (ILIKE)          [10] Resumo de peso (MIN/MAX/AVG/HAVING)")
            print(" -- Conjuntos, Subconsultas, CTEs, Janela e OLAP --")
            print(" [11] Consulta E vacina (INTERSECT)    [12] Consulta SEM vacina (EXCEPT)")
            print(" [13] Animais sem consulta (NOT IN)    [14] Peso acima da especie (ALL/SOME)")
            print(" [15] Tutores c/ pet vacinado (EXISTS) [16] Pets sem vacina (NOT EXISTS)")
            print(" [17] Tutores especies unicas (UNIQUE) [18] Peso vs media (Escalar+CAST)")
            print(" [19] Resumo por tutor (Subq. FROM)    [20] Atendimentos (WITH / CTE)")
            print(" [21] Reforcos anuais (WITH RECURSIVE) [22] Ranking e tercis (RANK+NTILE)")
            print(" [23] OLAP consultas (ROLLUP+GROUPING) [24] OLAP animais (CUBE+GROUPING)")
            print(" [25] Ficha resumida por ID (fetchone)")
            print(" -- Cobertura Completa SQL & Funcoes Extras PostgreSQL --")
            print(" [26] Atendimentos completos (JOIN)    [27] Pets c/ ou s/ consulta (LEFT)")
            print(" [28] Prontuarios (NATURAL JOIN)       [29] Prefixo de nome (LIKE '%')")
            print(" [30] Peso medio por especie (AVG)     [31] Ordenacao composta (ASC/DESC)")
            print(" [32] Especies populares (HAVING)      [33] Todas as especies (SELECT ALL)")
            print(" [34] Filtro composto (OR/AND/NOT/<>)  [35] Alergias (USING + IS [NOT] NULL)")
            print(" [36] Comparar INNER/LEFT/RIGHT/FULL   [37] Escala Clinica x Vet (CROSS)")
            print(" [38] View Prontuarios (vw_prontuario) [39] Auditoria CHECKs e TRIGGERs")
            print(" [40] CRMV padrao '_' + Texto (UPPER)  [41] Idade dos animais (AGE/EXTRACT)")
            print(" [42] Consultas por mes (DATE_TRUNC)   [43] Carteira vacinal (STRING_AGG)")
            print(" [44] Linha do tempo (ROW_NUMBER/LAG)  [45] Extremos (GREATEST/LEAST)")
            print(" [0]  Sair")
            print("=" * 62)

            opcao = input("Digite a opcao: ").strip()
            try:
                continuar = _executar_opcao(conexao, opcao)
                if not continuar:
                    break
            except (ValueError, pyodbc.Error) as erro:
                conexao.rollback()
                print(f"\nErro ao executar relatorio: {erro}")
    except (KeyboardInterrupt, EOFError):
        print("\nOperacao interrompida. Encerrando...")
    finally:
        conexao.close()


if __name__ == "__main__":
    main()
