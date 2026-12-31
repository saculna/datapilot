import json
import os
from decimal import Decimal
from pathlib import Path
from typing import Callable, cast

import pandas as pd
from dotenv import load_dotenv
from openrouter import OpenRouter
from openrouter.components import ChatFunctionToolFunctionTypedDict, ChatMessagesTypedDict

from src.metrics import (
    faturamento,
    faturamento_por,
    faturamento_por_mes,
    receita_media_por_cliente,
    ticket_medio,
    total_pedidos,
)

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
DEFAULT_MODEL = "openrouter/free"
MAX_TOOL_ROUNDS = 3


def _tool(name: str, description: str) -> ChatFunctionToolFunctionTypedDict:
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": {"type": "object", "properties": {}}},
    }


TOOLS: list[ChatFunctionToolFunctionTypedDict] = [
    _tool("sales_summary", "Retorna os principais indicadores das vendas, inclusive por status, categoria e cidade."),
    _tool("monthly_revenue", "Retorna o faturamento agrupado por mês."),
    _tool("average_revenue_per_client", "Retorna a receita média por cliente, considerando pedidos concluídos."),
    _tool("top_cities", "Retorna as 5 cidades com maior faturamento."),
    _tool("cancellation_rate", "Retorna a taxa de cancelamento dos pedidos, em percentual."),
]


def execute_tool(name: str, df: pd.DataFrame) -> dict[str, object]:
    tools: dict[str, Callable[[], dict[str, object]]] = {
        "sales_summary": lambda: {
            "total_orders": total_pedidos(df),
            "total_revenue": faturamento(df),
            "average_ticket_value": ticket_medio(df),
            "orders_by_status": df["status"].value_counts().to_dict(),
            "revenue_by_category": faturamento_por(df, "category").to_dict(orient="records"),
            "revenue_by_city": faturamento_por(df, "city").to_dict(orient="records"),
        },
        "monthly_revenue": lambda: {"monthly_revenue": faturamento_por_mes(df).to_dict(orient="records")},
        "average_revenue_per_client": lambda: {"average_revenue_per_client": receita_media_por_cliente(df)},
        "top_cities": lambda: {
            "top_cities": faturamento_por(df, "city").nlargest(5, "faturamento").to_dict(orient="records")
        },
        "cancellation_rate": lambda: {
            "cancellation_rate": round(100 * float((df["status"] == "cancelled").mean()), 2) if len(df) else 0.0
        },
    }
    tool = tools.get(name)
    return tool() if tool else {"error": f"Ferramenta desconhecida: {name}"}


def _json_default(value: object) -> object:
    if isinstance(value, Decimal):
        return str(value)
    if hasattr(value, "item"):  # números do numpy/pandas
        return value.item()
    return str(value)  # datas e períodos


SYSTEM_PROMPT = """You are a sales data assistant.
Answer in Brazilian Portuguese, clearly and without inventing data.
Always get the numbers from the tools. If they are not enough to answer, say that you do not know based on the data."""


def ask_openrouter(question: str, df: pd.DataFrame) -> str:
    load_dotenv(ENV_PATH)
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return "Defina OPENROUTER_API_KEY no arquivo .env para conversar com os dados."

    messages: list[ChatMessagesTypedDict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    try:
        with OpenRouter(api_key=api_key, timeout_ms=60_000) as client:
            for _ in range(MAX_TOOL_ROUNDS + 1):
                response = client.chat.send(
                    model=os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL),
                    messages=messages,
                    tools=TOOLS,
                    tool_choice="auto",
                )
                message = response.choices[0].message
                tool_calls = message.tool_calls or []
                if not tool_calls:
                    if isinstance(message.content, str) and message.content:
                        return message.content
                    return "O modelo não retornou uma resposta válida. Tente novamente."

                messages.append(
                    cast(ChatMessagesTypedDict, cast(object, message.model_dump(exclude_none=True)))
                )
                for tool_call in tool_calls:
                    try:
                        json.loads(tool_call.function.arguments or "{}")
                    except json.JSONDecodeError:
                        result = {"error": "Argumentos inválidos para a ferramenta."}
                    else:
                        result = execute_tool(tool_call.function.name, df)
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": json.dumps(result, ensure_ascii=False, default=_json_default),
                        }
                    )
        return "Não foi possível concluir a análise no número permitido de consultas."
    except Exception as exc:
        print(exc)
        return "Não foi possível conectar ao OpenRouter. Tente novamente."
