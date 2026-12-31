# DataPilot

Painel de vendas em Streamlit com um chat que responde perguntas sobre os dados.

## O que faz

- Mostra receita total, pedidos, ticket médio e receita média por cliente
- Mostra receita por mês, faturamento por categoria, top 5 cidades e a lista de pedidos
- Filtra o painel por categoria
- Responde perguntas no menu "Converse com os dados" (o chat usa a base completa, sem o filtro do painel)

## De onde vêm os dados

Base de vendas do desafio de projeto Data Pilot (DIO / Santander), em `data/sales.csv`.
O `main.py` faz a limpeza e gera `data_processed/sales_clean.csv`, usado pelo app.

## Como instalar, configurar e rodar

1. Instale o [uv](https://docs.astral.sh/uv/) ou pelo pip `py -m pip install uv` 
2. Clone o repositório.
3. Copie `.env.example` para `.env` e coloque a sua chave do OpenRouter.
4. Rode:

```
uv sync
uv run python main.py
uv run streamlit run src/app.py
```

ou

```
py -m uv sync
py -m uv run python main.py
py -m uv run streamlit run src/app.py
```

## Ferramentas que o modelo pode chamar

| Ferramenta | O que retorna |
| --- | --- |
| `sales_summary` | Indicadores gerais, por status, categoria e cidade |
| `monthly_revenue` | Faturamento por mês |
| `cancellation_rate` | Taxa de cancelamento (%) |
| `average_revenue_per_client` | Receita média por cliente (pedidos concluídos) |
| `top_cities` | As 5 cidades com maior faturamento |

## Melhoria escolhida

Nova métrica de receita média por cliente e gráfico das 5 cidades que mais faturam,
ambos também disponíveis como ferramentas do chat.

## Telas

### Painel<img width="3440" height="3068" alt="painel" src="https://github.com/user-attachments/assets/14c769ef-f6ed-4f94-ae9a-e8d3c6200e51" />


### Conversa respondida<img width="1491" height="841" alt="chat" src="https://github.com/user-attachments/assets/266a7f1e-d5e5-49cf-9d19-65a3bb013d33" />

