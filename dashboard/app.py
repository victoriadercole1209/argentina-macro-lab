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

GAP_COL = {
    "blue": "brecha_blue_oficial_pct",
    "mep": "brecha_mep_oficial_pct",
    "ccl": "brecha_ccl_oficial_pct",
}


def month_label(ts) -> str:
    return pd.Timestamp(ts).strftime("%b %Y")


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
    "### Did the dollar beat inflation? · *Data from ArgentinaDatos, BCRA and INDEC*"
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
    st.markdown("---")
    st.caption(
        "Method: monthly averages of daily quotes vs. monthly CPI. "
        "CPI series filtered to 2011+ to match FX coverage. "
        "Note: official INDEC CPI for 2011–2015 has known measurement caveats."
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
latest_month = month_label(latest["mes"])

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"Current rate ({latest_month})", f"${latest['cotizacion_promedio']:,.0f}")
c2.metric(
    f"Monthly inflation ({latest_month})",
    f"{latest['inflacion_mensual_pct']:.2f}%",
)
c3.metric(
    f"Monthly dollar change ({latest_month})",
    f"{latest['var_dolar_mensual_pct']:+.2f}%",
)
delta_pct = latest["rendimiento_real_pct"]
c4.metric(
    f"Real return ({latest_month})",
    f"{delta_pct:+.2f}%",
    delta=f"{'beat' if delta_pct >= 0 else 'lost vs.'} inflation",
    delta_color="normal" if delta_pct >= 0 else "inverse",
)

if not df_riesgo.empty or not df_emae.empty:
    r1, r2 = st.columns(2)
    if not df_riesgo.empty:
        last_r = df_riesgo.iloc[-1]
        r1.metric(
            f"Latest country risk ({pd.Timestamp(last_r['fecha']).strftime('%b %d, %Y')})",
            f"{last_r['riesgo_pais_puntos']:,.0f} bps",
        )
    if not df_emae.empty:
        last_e = df_emae.iloc[-1]
        r2.metric(
            f"Latest EMAE index ({month_label(last_e['mes'])})",
            f"{last_e['emae_indice']:,.2f}",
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
    "How much would you have today if you had invested \\$X at the average price of a given month? "
    "Dollar and CPI are aligned: the dollar is measured from the start month's average to the last "
    "month with published CPI, and inflation is accumulated from the month after start through that same last month."
)

col1, col2 = st.columns(2)
monto = col1.number_input(
    "Initial amount (ARS)", min_value=1000, value=100_000, step=10_000
)
fecha_inicio = col2.date_input(
    "Start date", value=pd.Timestamp("2024-01-01").date()
)

mes_inicio = pd.Timestamp(fecha_inicio).replace(day=1)

df_infl = (
    df_dolar[df_dolar["inflacion_mensual_pct"].notna()]
    .drop_duplicates("mes")[["mes", "inflacion_mensual_pct"]]
    .sort_values("mes")
)

if df_infl.empty:
    st.warning("No CPI data available.")
    st.stop()

last_infl_month = df_infl["mes"].max()

if mes_inicio > last_infl_month:
    st.warning(
        f"Start date ({month_label(mes_inicio)}) is after the last month with published CPI "
        f"({month_label(last_infl_month)}). Pick an earlier date."
    )
    st.stop()

infl_pesos = df_infl[df_infl["mes"] > mes_inicio]
infl_acum_pesos = (1 + infl_pesos["inflacion_mensual_pct"] / 100).prod() - 1

rows = [
    {
        "Alternative": "Pesos (not invested)",
        "From": month_label(mes_inicio),
        "To": month_label(last_infl_month),
        "Dollars bought": "—",
        "Value today (ARS)": float(monto),
        "Nominal return": "0.0%",
        "Real return": f"{(1 / (1 + infl_acum_pesos) - 1) * 100:+.1f}%",
    }
]

for t in tipos:
    df_t = (
        df_dolar[
            (df_dolar["tipo_dolar"] == t)
            & (df_dolar["mes"] >= mes_inicio)
            & (df_dolar["mes"] <= last_infl_month)
        ]
        .sort_values("mes")
    )
    if df_t.empty:
        continue
    start_row = df_t.iloc[0]
    end_row = df_t.iloc[-1]
    start_m = start_row["mes"]
    end_m = end_row["mes"]

    if start_m > mes_inicio:
        st.caption(
            f"{TIPO_LABELS.get(t, t.title())}: no data for {month_label(mes_inicio)}; "
            f"using {month_label(start_m)} as start."
        )

    nominal = end_row["cotizacion_promedio"] / start_row["cotizacion_promedio"] - 1
    dols = monto / start_row["cotizacion_promedio"]
    valor = dols * end_row["cotizacion_promedio"]

    infl_t = df_infl[(df_infl["mes"] > start_m) & (df_infl["mes"] <= end_m)]
    infl_acum = (1 + infl_t["inflacion_mensual_pct"] / 100).prod() - 1
    real = (1 + nominal) / (1 + infl_acum) - 1

    rows.append(
        {
            "Alternative": TIPO_LABELS.get(t, t.title()),
            "From": month_label(start_m),
            "To": month_label(end_m),
            "Dollars bought": f"{dols:,.2f}",
            "Value today (ARS)": round(valor, 0),
            "Nominal return": f"{nominal * 100:+.1f}%",
            "Real return": f"{real * 100:+.1f}%",
        }
    )

alt_df = pd.DataFrame(rows).sort_values("Value today (ARS)", ascending=False)
alt_df["Value today (ARS)"] = alt_df["Value today (ARS)"].apply(lambda x: f"${x:,.0f}")
st.dataframe(alt_df, use_container_width=True, hide_index=True)
st.caption(
    f"Window: {month_label(mes_inicio)} → {month_label(last_infl_month)} · monthly averages · "
    f"inflation accumulated from the month after start through {month_label(last_infl_month)}."
)

st.info(
    f"**Cumulative inflation over the period:** {infl_acum_pesos * 100:.1f}%. "
    f"In pesos, \\${monto:,.0f} from {month_label(mes_inicio)} is equivalent to "
    f"\\${monto / (1 + infl_acum_pesos):,.0f} today in purchasing power."
)

ctx_rows = []
if not df_riesgo.empty:
    r_m = df_riesgo.copy()
    r_m["mes"] = r_m["fecha"].dt.to_period("M").dt.to_timestamp()
    r_sub = r_m[(r_m["mes"] >= mes_inicio) & (r_m["mes"] <= last_infl_month)]
    if not r_sub.empty:
        ctx_rows.append(
            {
                "Indicator": "Country risk (bps)",
                "At start": round(r_sub.iloc[0]["riesgo_pais_puntos"], 1),
                "Latest": round(r_sub.iloc[-1]["riesgo_pais_puntos"], 1),
            }
        )
if not df_emae.empty:
    e_m = df_emae.copy()
    e_m["mes"] = pd.to_datetime(e_m["mes"]).dt.to_period("M").dt.to_timestamp()
    e_sub = e_m[(e_m["mes"] >= mes_inicio) & (e_m["mes"] <= last_infl_month)]
    if not e_sub.empty:
        ctx_rows.append(
            {
                "Indicator": "EMAE index",
                "At start": round(e_sub.iloc[0]["emae_indice"], 2),
                "Latest": round(e_sub.iloc[-1]["emae_indice"], 2),
            }
        )
if ctx_rows:
    st.markdown("**Macro context at start vs. latest (same window):**")
    st.dataframe(pd.DataFrame(ctx_rows), use_container_width=True, hide_index=True)

st.markdown("---")

st.subheader("Cross-Indicator Correlations (monthly changes)")
st.markdown(
    "Monthly **changes** (MoM), common window across all series. Levels are differenced to avoid "
    "spurious correlation from trends."
)

series = {}
series[f"{label_tipo} change %"] = df.set_index("mes")["var_dolar_mensual_pct"]
series["Inflation %"] = df.set_index("mes")["inflacion_mensual_pct"]

gap_col = GAP_COL.get(tipo)
if gap_col:
    b = df_brecha[["mes", gap_col]].copy()
    b["mes"] = pd.to_datetime(b["mes"]).dt.to_period("M").dt.to_timestamp()
    b = b.set_index("mes")[gap_col].sort_index()
    series["FX gap Δ (pp)"] = b.diff()
elif tipo == "oficial":
    st.caption(
        "FX gap is measured against the official rate; select blue, MEP or CCL to include it."
    )

if not df_riesgo.empty:
    r = df_riesgo.copy()
    r["mes"] = r["fecha"].dt.to_period("M").dt.to_timestamp()
    r = r.groupby("mes")["riesgo_pais_puntos"].mean().sort_index()
    series["Country risk Δ (bps)"] = r.diff()

if not df_reservas.empty:
    res = df_reservas.copy()
    res["mes"] = res["fecha"].dt.to_period("M").dt.to_timestamp()
    res = res.groupby("mes")["reservas_usd_millones"].mean().sort_index()
    series["Reserves MoM %"] = res.pct_change() * 100

if not df_emae.empty:
    e = df_emae.copy()
    e["mes"] = pd.to_datetime(e["mes"]).dt.to_period("M").dt.to_timestamp()
    e = e.set_index("mes")["emae_indice"].sort_index()
    series["EMAE MoM %"] = e.pct_change() * 100

corr_df = pd.DataFrame(series).dropna(how="any")
if len(corr_df) >= 12:
    corr = corr_df.corr()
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
    st.caption(
        f"Common window: {month_label(corr_df.index.min())} → {month_label(corr_df.index.max())} · "
        f"n={len(corr_df)} months"
    )
else:
    st.info("Not enough overlapping months to compute correlations.")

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
    latest_emae_month = df_emae["mes"].max().strftime("%b %Y")
    st.caption(
        f"The series used here currently ends in {latest_emae_month}. "
        "INDEC may have published newer months under a different series base."
    )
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