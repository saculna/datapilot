from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "sales.csv"
CLEAN_PATH = ROOT / "data_processed" / "sales_clean.csv"

TEXT_COLUMNS = ["order_id", "customer_id", "city", "category", "product", "status"]
NUMBER_COLUMNS = ["quantity", "unit_price", "total_amount"]


def _to_float(value: object) -> float:
    """Troca vírgula decimal por ponto. '1.299,00' vira 1299.00."""
    text = str(value).strip().replace(" ", "")
    if text == "" or text.lower() == "nan":
        return float("nan")
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    return float(text)


def _to_date(value: object) -> pd.Timestamp:
    """Aceita YYYY-MM-DD e DD/MM/YYYY. Data inválida vira NaT."""
    text = str(value).strip()
    parsed = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    if pd.isna(parsed):
        parsed = pd.to_datetime(text, format="%d/%m/%Y", errors="coerce")
    return parsed


def limpar(df: pd.DataFrame) -> pd.DataFrame:
    """Padroniza textos, datas e números e remove duplicatas."""
    dados = df.copy()

    for coluna in TEXT_COLUMNS:
        dados[coluna] = (
            dados[coluna]
            .astype("string")
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

    dados["status"] = dados["status"].str.lower()

    for coluna in NUMBER_COLUMNS:
        dados[coluna] = dados[coluna].map(_to_float)

    dados["order_date"] = dados["order_date"].map(_to_date)
    dados = dados.drop_duplicates()
    dados = dados.dropna(subset=["order_date", "quantity", "unit_price", "total_amount"])
    dados["quantity"] = dados["quantity"].round().astype(int)
    dados["order_date"] = dados["order_date"].dt.strftime("%Y-%m-%d")

    return dados.sort_values(["order_date", "order_id"]).reset_index(drop=True)


def preparar(
    origem: Path = RAW_PATH,
    destino: Path = CLEAN_PATH,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Gera a base limpa e devolve o DataFrame com a contagem de linhas."""
    bruto = pd.read_csv(origem, dtype=str)
    limpo = limpar(bruto)
    destino.parent.mkdir(parents=True, exist_ok=True)
    limpo.to_csv(destino, index=False)
    return limpo, {"brutos": len(bruto), "limpos": len(limpo)}
