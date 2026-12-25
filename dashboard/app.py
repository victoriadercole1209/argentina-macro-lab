"""Argentina Macro Lab — Dashboard (English UI)."""

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Argentina Macro Lab", page_icon="📊", layout="wide")

DATA_DIR = Path(__file__).parent / "data"

TIPO_LABELS = {
    "oficial": "Official",
    "blue": "Blue",
    "mep": "MEP",
    "ccl": "CCL",
}


@st.cache_data
def load_data():
    df_dolar = pd.read_csv(DATA_DIR / "fct_dolar_vs_inflacion.csv", parse_dates=["mes"])
    df_brecha = pd.read_csv(DATA_DIR / "fct_brecha_cambiaria.csv", parse_dates=["mes"])
    reservas_path = DATA_DIR / "fct_reservas.csv"
    df_reservas = (
        pd.read_csv(reservas_path, parse_dates=["fecha"])
        if reservas_path.exists()
        else pd.DataFrame(columns=["fecha", "reservas_usd_millones"])
    )
    riesgo_path = DATA_DIR / "fct_riesgo_pais.csv"
    df_riesgo = (
        pd.read_csv(riesgo_path, parse_dates=["fecha"])
        if riesgo_path.exists()
        else pd.DataFrame(columns=["fecha", "riesgo_pais_puntos"])
    )
    emae_path = DATA_DIR / "fct_emae.csv"
    df_emae = (
        pd.read_csv(emae_path, parse_dates=["mes"])
        if emae_path.exists()
        else pd.DataFrame(columns=["mes", "emae_indice"])
    )
    return df_dolar, df_brecha, df_reservas, df_riesgo, df_emae


st.title("🇦🇷 Argentina Macro Lab")
st.markdown(
    "### Did the dollar beat inflation? · *Official data from ArgentinaDatos, BCRA and INDEC*"
)

try:
    df_dolar, df_brecha, df_reservas, df_riesgo, df_emae = load_data()
except FileNotFoundError:
    st.error(
        "No data available yet. Run the pipeline first: "
        "`python ingestion/ingest.py && cd dbt_project && dbt build --profiles-dir . && "
        "cd .. && python scripts/export_dashboard_data.py`"
    )
    st.stop()

tipos = sorted(df_dolar["tipo_dolar"].unique())

with st.sidebar:
    st.header("Filters")
    tipo = st.selectbox(
        "Exchange rate type",
        tipos,
        format_func=lambda x: TIPO_LABELS.get(x, x.title()),
    )
    st.markdown("---")
    st.markdown(
        "**Sources:** [ArgentinaDatos](https://argentinadatos.com) · "
        "[BCRA](https://www.bcra.gob.ar) · "
        "[datos.gob.ar](https://datos.gob.ar)"
    )

label_tipo = TIPO_LABELS.get(tipo, tipo.title())

df = (
    df_dolar[
        (df_dolar["tipo_dolar"] == tipo) & df_dolar["inflacion_mensual_pct"].notna()
    ]
    .sort_values("mes")
    .copy()
)

if df.empty:
    st.warning(f"No inflation data available for '{label_tipo}'.")
    st.stop()

latest = df.iloc[-1]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Current rate", f"${latest['cotizacion_promedio']:,.0f}")
c2.metric("Monthly inflation", f"{latest['inflacion_mensual_pct']:.2f}%")
c3.metric("Monthly dollar change", f"{latest['var_dolar_mensual_pct']:+.2f}%")
delta_pct = latest["rendimiento_real_pct"]
c4.metric(
    "Real return",
    f"{delta_pct:+.2f}%",
    delta=f"{'beat' if delta_pct >= 0 else 'lost vs.'} inflation",
    delta_color="normal" if delta_pct >= 0 else "inverse",
)

if not df_riesgo.empty or not df_emae.empty:
    r1, r2 = st.columns(2)
    if not df_riesgo.empty:
        r1.metric(
            "Latest country risk (EMBI+)",
            f"{df_riesgo.iloc[-1]['riesgo_pais_puntos']:,.0f} bps",
        )
    if not df_emae.empty:
        r2.metric(
            "Latest EMAE index",
            f"{df_emae.iloc[-1]['emae_indice']:,.2f}",
        )

st.markdown("---")

st.subheader(f"Monthly evolution: {label_tipo} vs. inflation")
fig = px.line(
    df,
    x="mes",
    y=["var_dolar_mensual_pct", "inflacion_mensual_pct"],
    labels={"value": "Change %", "variable": "Series", "mes": "Month"},
    color_discrete_sequence=["#1f77b4", "#d62728"],
)
fig.for_each_trace(
    lambda t: t.update(
        name="Dollar change %"
        if t.name == "var_dolar_mensual_pct"
        else "Inflation %"
    )
)
fig.update_layout(legend_title="", hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Monthly real return (dollar change − inflation)")
colors = ["#2ca02c" if v >= 0 else "#d62728" for v in df["rendimiento_real_pct"]]
fig2 = px.bar(
    df,
    x="mes",
    y="rendimiento_real_pct",
    labels={"rendimiento_real_pct": "%", "mes": "Month"},
)
fig2.update_traces(marker_color=colors)
fig2.add_hline(y=0, line_dash="dash", line_color="black", opacity=0.4)
st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

st.subheader("💰 Purchasing Power Simulator")
st.markdown(
    "How much would you have today if you had invested \\$X on the first day of a given month "
    "in each alternative?"
)

col1, col2 = st.columns(2)
monto = col1.number_input(
    "Initial amount (ARS)", min_value=1000, value=100_000, step=10_000
)
fecha_inicio = col2.date_input(
    "Start date", value=pd.Timestamp("2024-01-01").date()
)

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
            "Alternative": TIPO_LABELS.get(t, t.title()),
            "Dollars bought": round(cantidad_dolares, 2),
            "Value today (ARS)": round(valor_hoy, 0),
            "Return": f"{(valor_hoy / monto - 1) * 100:+.1f}%",
        }
    )

if alternativas:
    alt_df = pd.DataFrame(alternativas).sort_values(
        "Value today (ARS)", ascending=False
    )
    alt_df["Value today (ARS)"] = alt_df["Value today (ARS)"].apply(
        lambda x: f"${x:,.0f}"
    )
    st.dataframe(alt_df, use_container_width=True, hide_index=True)

df_periodo = df[df["mes"] >= mes_inicio]
if not df_periodo.empty:
    inflacion_acum = (1 + df_periodo["inflacion_mensual_pct"] / 100).prod() - 1
    st.info(
        f"**Cumulative inflation over the period:** {inflacion_acum * 100:.1f}%. "
        f"In pesos, \\${monto:,.0f} from {mes_inicio.date()} is equivalent to "
        f"\\${monto / (1 + inflacion_acum):,.0f} today in purchasing power."
    )

    # Contexto macro (riesgo país y EMAE) en fecha de inicio vs último dato
    ctx_rows = []
    if not df_riesgo.empty:
        r_m = df_riesgo.copy()
        r_m["mes"] = pd.to_datetime(r_m["fecha"]).dt.to_period("M").dt.to_timestamp()
        r_sub = r_m[r_m["mes"] >= mes_inicio]
        if not r_sub.empty:
            ctx_rows.append(
                {
                    "Indicator": "Country risk (bps)",
                    "At start": round(r_sub.iloc[0]["riesgo_pais_puntos"], 1),
                    "Latest": round(r_m.iloc[-1]["riesgo_pais_puntos"], 1),
                }
            )
    if not df_emae.empty:
        e_m = df_emae.copy()
        e_m["mes"] = pd.to_datetime(e_m["mes"]).dt.to_period("M").dt.to_timestamp()
        e_sub = e_m[e_m["mes"] >= mes_inicio]
        if not e_sub.empty:
            ctx_rows.append(
                {
                    "Indicator": "EMAE index",
                    "At start": round(e_sub.iloc[0]["emae_indice"], 2),
                    "Latest": round(e_m.iloc[-1]["emae_indice"], 2),
                }
            )
    if ctx_rows:
        st.markdown("**Macro context at start vs. latest:**")
        st.dataframe(pd.DataFrame(ctx_rows), use_container_width=True, hide_index=True)

st.markdown("---")

st.subheader("Cross-Indicator Correlations (monthly)")
st.markdown(
    "How the selected dollar, inflation, FX gap, BCRA reserves, country risk and EMAE move together."
)

d_sel = df[["mes", "var_dolar_mensual_pct", "inflacion_mensual_pct"]].copy().rename(
    columns={
        "var_dolar_mensual_pct": f"{label_tipo} change %",
        "inflacion_mensual_pct": "Inflation %",
    }
)
frames = [d_sel.set_index("mes")]

if not df_brecha.empty:
    b = df_brecha[["mes", "brecha_blue_oficial_pct"]].copy()
    b["mes"] = pd.to_datetime(b["mes"]).dt.to_period("M").dt.to_timestamp()
    frames.append(
        b.set_index("mes").rename(
            columns={"brecha_blue_oficial_pct": "FX gap (Blue/Official) %"}
        )
    )

if not df_riesgo.empty:
    r = df_riesgo.copy()
    r["mes"] = pd.to_datetime(r["fecha"]).dt.to_period("M").dt.to_timestamp()
    frames.append(r.groupby("mes")["riesgo_pais_puntos"].mean().to_frame("Country risk (bps)"))

if not df_reservas.empty:
    res = df_reservas.copy()
    res["mes"] = pd.to_datetime(res["fecha"]).dt.to_period("M").dt.to_timestamp()
    frames.append(
        res.groupby("mes")["reservas_usd_millones"].mean().to_frame("Reserves (USD M)")
    )

if not df_emae.empty:
    e = df_emae.copy()
    e["mes"] = pd.to_datetime(e["mes"]).dt.to_period("M").dt.to_timestamp()
    frames.append(
        e.set_index("mes")[["emae_indice"]].rename(columns={"emae_indice": "EMAE index"})
    )

macro_monthly = pd.concat(frames, axis=1).dropna(how="all")
corr = macro_monthly.corr(numeric_only=True)

fig_corr = px.imshow(
    corr,
    text_auto=".2f",
    color_continuous_scale="RdBu_r",
    zmin=-1,
    zmax=1,
    aspect="auto",
)
fig_corr.update_layout(height=520, margin=dict(l=10, r=10, t=30, b=10))
st.plotly_chart(fig_corr, use_container_width=True)

st.markdown("---")

st.subheader("BCRA International Reserves (USD millions)")
if not df_reservas.empty:
    fig_res = px.line(
        df_reservas,
        x="fecha",
        y="reservas_usd_millones",
        labels={"fecha": "Date", "reservas_usd_millones": "Reserves (USD millions)"},
        color_discrete_sequence=["#2ca02c"],
    )
    fig_res.update_layout(showlegend=False, hovermode="x unified")
    st.plotly_chart(fig_res, use_container_width=True)
else:
    st.info("Reserves data will appear after the next pipeline run.")

st.markdown("---")

st.subheader("Country Risk (EMBI+ Argentina, basis points)")
if not df_riesgo.empty:
    fig_rp = px.line(
        df_riesgo,
        x="fecha",
        y="riesgo_pais_puntos",
        labels={"fecha": "Date", "riesgo_pais_puntos": "Country risk (bps)"},
        color_discrete_sequence=["#ff7f0e"],
    )
    fig_rp.update_layout(showlegend=False, hovermode="x unified")
    st.plotly_chart(fig_rp, use_container_width=True)
else:
    st.info("Country risk data will appear after the next pipeline run.")

st.markdown("---")

st.subheader("EMAE — Monthly Economic Activity Estimator (index)")
if not df_emae.empty:
    fig_emae = px.line(
        df_emae,
        x="mes",
        y="emae_indice",
        labels={"mes": "Month", "emae_indice": "EMAE index"},
        color_discrete_sequence=["#9467bd"],
    )
    fig_emae.update_layout(showlegend=False, hovermode="x unified")
    st.plotly_chart(fig_emae, use_container_width=True)
else:
    st.info("EMAE data will appear after the next pipeline run.")

st.markdown("---")

st.subheader("Exchange rate gap (monthly)")
df_brecha_plot = df_brecha.dropna(subset=["brecha_blue_oficial_pct"]).rename(
    columns={
        "brecha_blue_oficial_pct": "Blue / Official",
        "brecha_mep_oficial_pct": "MEP / Official",
        "brecha_ccl_oficial_pct": "CCL / Official",
    }
)
fig3 = px.line(
    df_brecha_plot,
    x="mes",
    y=["Blue / Official", "MEP / Official", "CCL / Official"],
    labels={"value": "Gap %", "variable": "Pair", "mes": "Month"},
)
fig3.update_layout(legend_title="", hovermode="x unified")
st.plotly_chart(fig3, use_container_width=True)