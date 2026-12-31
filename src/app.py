import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.llm import ask_openrouter
from src.metrics import (
    faturamento,
    faturamento_por,
    faturamento_por_mes,
    formatar_reais,
    receita_media_por_cliente,
    ticket_medio,
    total_pedidos,
)
from src.preprocess import CLEAN_PATH

st.set_page_config(page_title="DataPilot", page_icon=":material/space_dashboard:", layout="wide")
st.markdown(
    """<style>
.block-container {max-width: 1650px; padding: 5rem 6rem;}
h1 {font-size: 4rem !important;}
[data-testid="stMetricValue"] {font-size: 3.1rem;}
@media (max-width: 700px) {.block-container {padding: 4rem 1rem;}}
</style>""",
    unsafe_allow_html=True,
)

@st.cache_data
def carregar_dados(caminho: str) -> pd.DataFrame:
    return pd.read_csv(caminho)


if not CLEAN_PATH.exists():
    st.error("A base limpa ainda não existe. No terminal, rode: py main.py")
    st.stop()

df = carregar_dados(str(CLEAN_PATH))


def painel_vendas():
    STATUS_PT = {"cancelled": "Cancelado", "completed": "Concluído", "pending": "Pendente"}

    # mantém as categorias marcadas ao trocar de tela
    if "categorias" in st.session_state:
        st.session_state.categorias = st.session_state.categorias

    with st.sidebar:
        st.header(":material/tune: Controle")
        st.caption("Filtre a visualização")
        categorias = st.pills(
            "Categorias", sorted(df["category"].dropna().unique()), selection_mode="multi", key="categorias"
        )

    df_filtrado = df[df["category"].isin(categorias)] if categorias else df

    titulo, selo = st.columns([4, 1], vertical_alignment="center")
    titulo.title(":material/space_dashboard: DataPilot")
    titulo.caption("Visão consolidada das vendas por categoria e período.")
    with selo.container(horizontal=True, horizontal_alignment="right"):
        st.badge("Painel de vendas", icon=":material/space_dashboard:", color="gray")

    por_mes = faturamento_por_mes(df_filtrado)

    esquerda, direita = st.columns([5, 3], gap="medium")
    with esquerda:
        st.metric(
            ":violet-badge[:material/paid: Receita total]",
            formatar_reais(faturamento(df_filtrado)),
            border=True,
            chart_data=None if por_mes.empty else por_mes["faturamento"].tolist(),
            chart_type="area",
            height=410,
        )
    with direita:
        st.metric(":blue-badge[:material/receipt_long: Pedidos]", total_pedidos(df_filtrado), border=True, height=195)
        st.metric(
            ":green-badge[:material/bar_chart: Ticket médio]",
            formatar_reais(ticket_medio(df_filtrado)),
            border=True,
            height=195,
        )

    with st.container(border=True):
        st.subheader(":material/trending_up: Receita por mês")
        if por_mes.empty:
            st.info("Nenhum pedido com esses filtros.")
        else:
            figura_mes = px.line(por_mes, x="mes", y="faturamento", markers=True, color_discrete_sequence=["#9a9ec4"])
            figura_mes.update_layout(margin=dict(l=0, r=0, t=8, b=0), xaxis_title=None, yaxis_title=None)
            st.plotly_chart(figura_mes, width="stretch")

    with st.container(border=True):
        st.subheader("Faturamento por categoria")
        por_categoria = faturamento_por(df_filtrado, "category")
        if por_categoria.empty:
            st.info("Nenhum pedido com esses filtros.")
        else:
            figura_categoria = px.bar(por_categoria, x="category", y="faturamento", color_discrete_sequence=["#9a9ec4"])
            figura_categoria.update_layout(
                margin=dict(l=0, r=0, t=8, b=0),
                xaxis_title=None,
                yaxis_title=None,
            )
            st.plotly_chart(figura_categoria, width="stretch")

    media_cliente = receita_media_por_cliente(df_filtrado)
    st.metric(
        ":orange-badge[:material/group: Receita média por cliente]",
        "Sem coluna de cliente" if media_cliente is None else formatar_reais(media_cliente),
        border=True,
    )

    with st.container(border=True):
        st.subheader(":material/location_city: Top 5 cidades")
        top = faturamento_por(df_filtrado, "city").nlargest(5, "faturamento")
        if top.empty:
            st.info("Nenhum pedido com esses filtros.")
        else:
            figura_cidades = px.bar(top, x="faturamento", y="city", orientation="h", color_discrete_sequence=["#9a9ec4"])
            figura_cidades.update_layout(
                margin=dict(l=0, r=0, t=8, b=0), xaxis_title=None, yaxis_title=None, yaxis_autorange="reversed"
            )
            st.plotly_chart(figura_cidades, width="stretch")

    with st.container(border=True):
        st.subheader("Pedidos")
        st.dataframe(df_filtrado.assign(status=df_filtrado["status"].replace(STATUS_PT)), hide_index=True, width="stretch")


def conversa():
    st.markdown(
        """<style>
[data-testid="stChatMessage"] p { font-size: 1.15rem; line-height: 1.7; }
[data-testid="stChatInput"] textarea { font-size: 1.1rem; }
</style>""",
        unsafe_allow_html=True,
    )
    _, meio, _ = st.columns([1, 3, 1])
    with meio:
        st.title(":material/forum: :violet[Converse com os dados]", anchor=False)
        st.caption("Pergunte sobre os indicadores calculados no painel.")
        messages = st.session_state.setdefault("data_chat_messages", [])

        with st.container(border=True):
            historico = st.container(height=420, border=False)
            question = st.chat_input("Faça uma pergunta sobre os dados", submit_mode="disable")

        with historico:
            for message in messages:
                with st.chat_message(message["role"], avatar=message.get("avatar")):
                    st.write(message["content"])
            if question:
                messages.append({"role": "user", "content": question})
                with st.chat_message("user"):
                    st.write(question)
                with st.chat_message("assistant", avatar=":material/robot_2:"):
                    with st.spinner("Consultando os dados..."):
                        answer = ask_openrouter(question, df)
                    st.write(answer)
                messages.append({"role": "assistant", "content": answer, "avatar": ":material/robot_2:"})


pagina = st.navigation(
    [
        st.Page(painel_vendas, title="Painel", icon=":material/space_dashboard:", url_path="painel", default=True),
        st.Page(conversa, title="Converse com os dados", icon=":material/forum:", url_path="conversa"),
    ]
)
pagina.run()
