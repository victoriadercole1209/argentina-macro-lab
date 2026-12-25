"""Argentina Macro Lab — Dashboard."""

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Argentina Macro Lab", page_icon="📊", layout="wide")

DATA_DIR = Path(__file__).parent / "data"


@st.cache_data
def load_data():
    df_dolar = pd.read_csv(DATA_DIR / "fct_dolar_vs_inflacion.csv", parse_dates=["mes"])
    df_brecha = pd.read_csv(DATA_DIR / "fct_brecha_cambiaria.csv", parse_dates=["mes"])
    return df_dolar, df_brecha


st.title("🇦🇷 Argentina Macro Lab")
st.markdown("### ¿El dólar le ganó a la inflación? · *Datos oficiales de ArgentinaDatos y BCRA*")

try:
    df_dolar, df_brecha = load_data()
except FileNotFoundError:
    st.error(
        "No hay datos disponibles todavía. Corré el pipeline con "
        "`python ingestion/ingest.py && cd dbt_project && dbt build && cd .. && "
        "python scripts/export_dashboard_data.py` para generarlos."
    )
    st.stop()

tipos = sorted(df_dolar["tipo_dolar"].unique())

with st.sidebar:
    st.header("Filtros")
    tipo = st.selectbox("Tipo de dólar", tipos)
    st.markdown("---")
    st.markdown(
        "**Fuentes:** [ArgentinaDatos](https://argentinadatos.com) · "
        "[BCRA](https://www.bcra.gob.ar)"
    )

df = (
    df_dolar[(df_dolar["tipo_dolar"] == tipo) & df_dolar["inflacion_mensual_pct"].notna()]
    .sort_values("mes")
    .copy()
)

if df.empty:
    st.warning(f"No hay datos con inflación para '{tipo}'.")
    st.stop()

latest = df.iloc[-1]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Cotización actual", f"${latest['cotizacion_promedio']:,.0f}")
c2.metric("Inflación del mes", f"{latest['inflacion_mensual_pct']:.2f}%")
c3.metric(
    "Var. mensual del dólar",
    f"{latest['var_dolar_mensual_pct']:+.2f}%",
)
delta_pct = latest["rendimiento_real_pct"]
c4.metric(
    "Rendimiento real",
    f"{delta_pct:+.2f}%",
    delta=f"{'ganó' if delta_pct >= 0 else 'perdió'} vs. inflación",
    delta_color="normal" if delta_pct >= 0 else "inverse",
)

st.markdown("---")

st.subheader(f"Evolución mensual: {tipo} vs. inflación")
fig = px.line(
    df,
    x="mes",
    y=["var_dolar_mensual_pct", "inflacion_mensual_pct"],
    labels={"value": "Variación %", "variable": "Serie", "mes": "Mes"},
    color_discrete_sequence=["#1f77b4", "#d62728"],
)
fig.update_layout(legend_title="", hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Rendimiento real por mes (var. dólar − inflación)")
colors = ["#2ca02c" if v >= 0 else "#d62728" for v in df["rendimiento_real_pct"]]
fig2 = px.bar(df, x="mes", y="rendimiento_real_pct", labels={"rendimiento_real_pct": "%"})
fig2.update_traces(marker_color=colors)
fig2.add_hline(y=0, line_dash="dash", line_color="black", opacity=0.4)
st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

st.subheader("💰 Simulador de poder adquisitivo")
st.markdown(
    "¿Cuánto tendrías hoy si hubieras invertido $X el primer día del mes que elijas, "
    "en cada alternativa?"
)

col1, col2 = st.columns(2)
monto = col1.number_input("Monto inicial ($ARS)", min_value=1000, value=100_000, step=10_000)
fecha_inicio = col2.date_input("Fecha de inicio", value=pd.Timestamp("2024-01-01").date())

mes_inicio = pd.Timestamp(fecha_inicio).replace(day=1)

alternativas = []
for t in tipos:
    df_t = (
        df_dolar[(df_dolar["tipo_dolar"] == t) & (df_dolar["mes"] >= mes_inicio)]
        .sort_values("mes")
    )
    if df_t.empty:
        continue
    inicio = df_t.iloc[0]
    fin = df_t.iloc[-1]
    cantidad_dolares = monto / inicio["cotizacion_promedio"]
    valor_hoy = cantidad_dolares * fin["cotizacion_promedio"]
    alternativas.append(
        {
            "Alternativa": t,
            "Dólares comprados": round(cantidad_dolares, 2),
            "Valor hoy ($ARS)": round(valor_hoy, 0),
            "Variación": f"{(valor_hoy / monto - 1) * 100:+.1f}%",
        }
    )

if alternativas:
    alt_df = pd.DataFrame(alternativas).sort_values("Valor hoy ($ARS)", ascending=False)
    alt_df["Valor hoy ($ARS)"] = alt_df["Valor hoy ($ARS)"].apply(lambda x: f"${x:,.0f}")
    st.dataframe(alt_df, use_container_width=True, hide_index=True)

df_periodo = df[df["mes"] >= mes_inicio]
if not df_periodo.empty:
    inflacion_acum = (1 + df_periodo["inflacion_mensual_pct"] / 100).prod() - 1
    st.info(
        f"**Inflación acumulada del período:** {inflacion_acum * 100:.1f}%. "
        f"En pesos, ${monto:,.0f} de {mes_inicio.date()} equivalen a "
        f"${monto / (1 + inflacion_acum):,.0f} de hoy en poder de compra."
    )

st.markdown("---")

st.subheader("Brecha cambiaria (mensual)")
fig3 = px.line(
    df_brecha.dropna(subset=["brecha_blue_oficial_pct"]),
    x="mes",
    y=["brecha_blue_oficial_pct", "brecha_mep_oficial_pct", "brecha_ccl_oficial_pct"],
    labels={"value": "Brecha %", "variable": "Par", "mes": "Mes"},
)
fig3.update_layout(legend_title="", hovermode="x unified")
st.plotly_chart(fig3, use_container_width=True)