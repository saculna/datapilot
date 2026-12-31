import re

import pandas as pd

COLUNAS_FILTRO = (
    ("category", "categoria"),
    ("city", "cidade"),
    ("status", "status"),
    ("product", "produto"),
)


def total_pedidos(df: pd.DataFrame) -> int:
    return int(len(df))


def faturamento(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    return float(df["total_amount"].sum())


def ticket_medio(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    return float(df["total_amount"].mean())


def _com_mes(df: pd.DataFrame) -> pd.DataFrame:
    dados = df.copy()
    dados["order_date"] = pd.to_datetime(dados["order_date"])
    dados["mes"] = dados["order_date"].dt.to_period("M").astype(str)
    return dados


def faturamento_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["mes", "faturamento"])
    dados = _com_mes(df)
    return (
        dados.groupby("mes", as_index=False)["total_amount"]
        .sum()
        .rename(columns={"total_amount": "faturamento"})
        .sort_values("mes")
    )


def faturamento_por(df: pd.DataFrame, coluna: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[coluna, "faturamento", "pedidos"])
    return (
        df.groupby(coluna, as_index=False)
        .agg(faturamento=("total_amount", "sum"), pedidos=("order_id", "count"))
        .sort_values("faturamento", ascending=False)
    )


def formatar_reais(valor: float) -> str:
    return f"R$ {valor:,.2f}"


def _menciona(texto: str, valor: str) -> bool:
    return re.search(rf"\b{re.escape(valor.casefold())}\b", texto) is not None


def _aplicar_mencoes(pergunta: str, df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    texto = pergunta.casefold()
    resultado = df
    filtros: list[str] = []

    for coluna, rotulo in COLUNAS_FILTRO:
        valores = sorted(resultado[coluna].dropna().unique(), key=len, reverse=True)
        for valor in valores:
            if _menciona(texto, str(valor)):
                resultado = resultado[resultado[coluna].str.casefold() == str(valor).casefold()]
                filtros.append(f"{rotulo} {valor}")
                break

    return resultado, filtros


def _contexto(filtros: list[str]) -> str:
    if not filtros:
        return ""
    return " Filtro usado: " + ", ".join(filtros) + "."


def responder(pergunta: str, df: pd.DataFrame) -> str:
    """Responde perguntas simples de vendas usando os KPIs da base filtrada."""
    texto = pergunta.casefold()
    dados, filtros = _aplicar_mencoes(pergunta, df)
    contexto = _contexto(filtros)

    if dados.empty:
        return "Não encontrei pedidos com esse filtro." + contexto

    if "ticket" in texto:
        return f"O ticket médio é {formatar_reais(ticket_medio(dados))}." + contexto

    if "mês" in texto or "mensal" in texto or "mes " in texto:
        tabela = faturamento_por_mes(dados)
        linhas = [
            f"- {linha.mes}: {formatar_reais(linha.faturamento)}"
            for linha in tabela.itertuples(index=False)
        ]
        return "Faturamento por mês:\n" + "\n".join(linhas) + contexto

    if "categoria" in texto:
        return _ranking(dados, "category", "Faturamento por categoria:") + contexto

    if "cidade" in texto:
        return _ranking(dados, "city", "Faturamento por cidade:") + contexto

    if "produto" in texto:
        return _ranking(dados, "product", "Faturamento por produto:") + contexto

    if "status" in texto:
        return _ranking(dados, "status", "Faturamento por status:") + contexto

    if any(palavra in texto for palavra in ("faturamento", "receita", "faturou")):
        return (
            f"O faturamento é {formatar_reais(faturamento(dados))} "
            f"em {total_pedidos(dados)} pedidos."
            + contexto
        )

    if any(palavra in texto for palavra in ("pedido", "quantos", "quantidade")):
        return f"São {total_pedidos(dados)} pedidos." + contexto

    return (
        "Consigo calcular faturamento, ticket médio, total de pedidos "
        "e rankings por categoria, cidade, produto, status ou mês. "
        f"Você perguntou: {pergunta}"
    )


def _ranking(df: pd.DataFrame, coluna: str, titulo: str) -> str:
    tabela = faturamento_por(df, coluna)
    linhas = [
        f"- {getattr(linha, coluna)}: {formatar_reais(linha.faturamento)} ({int(linha.pedidos)} pedidos)"
        for linha in tabela.itertuples(index=False)
    ]
    return titulo + "\n" + "\n".join(linhas)


def receita_media_por_cliente(df):
    nomes = ["customer_id", "client_id", "customer", "client", "customer_name", "cliente_id", "cliente"]
    coluna = next((c for c in nomes if c in df.columns), None)
    if coluna is None:
        return None
    concluidos = df[df["status"] == "completed"]
    clientes = concluidos[coluna].nunique()
    return float(faturamento(concluidos)) / clientes if clientes else 0.0
