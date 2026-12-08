"""Agrupa eventos de autenticação de um CSV local e imprime alertas."""

import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

MINUTOS_POR_BLOCO = 5
LIMITE_FALHAS_POR_CONTA = 5
LIMITE_CONTAS_DISTINTAS = 4
CAMPOS = {"data_hora", "servico", "origem", "conta", "resultado"}


def analisar(caminho):
    totais = Counter()
    falhas = defaultdict(Counter)

    with caminho.open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if not CAMPOS.issubset(leitor.fieldnames or ()):
            raise ValueError("O CSV deve conter " + ", ".join(sorted(CAMPOS)))

        for linha in leitor:
            if any(not (linha[campo] or "").strip() for campo in CAMPOS):
                raise ValueError(f"Campos obrigatórios vazios na linha {leitor.line_num}")

            resultado = linha["resultado"].strip()
            if resultado not in {"falha", "sucesso"}:
                raise ValueError(f"Resultado inválido na linha {leitor.line_num}")

            instante = datetime.fromisoformat(linha["data_hora"].strip().replace("Z", "+00:00"))
            if instante.tzinfo is None:
                raise ValueError(f"Informe o fuso horário na linha {leitor.line_num}")

            totais[resultado] += 1
            if resultado == "falha":
                utc = instante.astimezone(timezone.utc)
                minuto = utc.minute - utc.minute % MINUTOS_POR_BLOCO
                bloco = utc.replace(minute=minuto, second=0, microsecond=0)
                chave = (bloco, linha["servico"].strip(), linha["origem"].strip())
                falhas[chave][linha["conta"].strip()] += 1

    return totais, falhas


def imprimir_relatorio(totais, falhas):
    quantidade_alertas = 0
    print(f"Eventos: {sum(totais.values())} | Falhas: {totais['falha']} | Sucessos: {totais['sucesso']}")
    for (bloco, servico, origem), contas in sorted(falhas.items()):
        contexto = f"{bloco:%Y-%m-%d %H:%M} UTC | {servico} | {origem}"
        for conta, quantidade in sorted(contas.items()):
            if quantidade >= LIMITE_FALHAS_POR_CONTA:
                print(f"{contexto} | Falhas concentradas: {quantidade} para {conta}")
                quantidade_alertas += 1
        if len(contas) >= LIMITE_CONTAS_DISTINTAS:
            print(f"{contexto} | Falhas distribuídas: {len(contas)} contas distintas")
            quantidade_alertas += 1
    print(f"Alertas: {quantidade_alertas}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Caminho do CSV com eventos de autenticação")
    args = parser.parse_args()
    try:
        totais, falhas = analisar(args.csv)
    except (OSError, ValueError, csv.Error) as erro:
        parser.exit(2, f"Erro ao ler os eventos: {erro}\n")
    imprimir_relatorio(totais, falhas)


if __name__ == "__main__":
    main()
