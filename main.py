import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.metrics import faturamento, formatar_reais, responder, ticket_medio, total_pedidos
from src.preprocess import CLEAN_PATH, preparar


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline do Data Pilot")
    parser.add_argument(
        "--pergunta",
        help="Pergunta para testar o agente sem abrir o navegador",
    )
    args = parser.parse_args()

    df, resumo = preparar()
    print(f"Linhas brutas: {resumo['brutos']}")
    print(f"Linhas limpas: {resumo['limpos']}")
    print(f"Arquivo: {CLEAN_PATH}")
    print(f"Pedidos: {total_pedidos(df)}")
    print(f"Faturamento: {formatar_reais(faturamento(df))}")
    print(f"Ticket médio: {formatar_reais(ticket_medio(df))}")

    if args.pergunta:
        print()
        print(responder(args.pergunta, df))


if __name__ == "__main__":
    main()
