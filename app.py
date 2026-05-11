import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def get_valid_token():
    try:
        client_id = st.secrets["STRAVA_CLIENT_ID"]
        client_secret = st.secrets["STRAVA_CLIENT_SECRET"]
        refresh_token = st.secrets["STRAVA_REFRESH_TOKEN"]
    except:
        client_id = os.getenv("STRAVA_CLIENT_ID")
        client_secret = os.getenv("STRAVA_CLIENT_SECRET")
        refresh_token = os.getenv("STRAVA_REFRESH_TOKEN")

    response = requests.post(
        "https://www.strava.com/oauth/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
    )
    data = response.json()
    return data["access_token"]

ACCESS_TOKEN = get_valid_token()

# ─── ESTILO GLOBAL ───────────────────────────────────────────────────────────
st.set_page_config(page_title="Strava Dashboard", page_icon="🔥", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@300;400;600&display=swap');

html, body, [class*="css"] {
    background-color: #0d0d0d;
    color: #f0f0f0;
    font-family: 'Inter', sans-serif;
}

h1, h2, h3 { font-family: 'Bebas Neue', sans-serif; letter-spacing: 2px; }

.metric-card {
    background: linear-gradient(135deg, #fc4c02, #ff8c00);
    border-radius: 16px;
    padding: 20px 24px;
    text-align: center;
    box-shadow: 0 0 30px rgba(252,76,2,0.35);
    transition: transform 0.2s;
}
.metric-card:hover { transform: translateY(-4px); }
.metric-label {
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: rgba(255,255,255,0.8);
    margin-bottom: 6px;
}
.metric-value {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 42px;
    color: white;
    line-height: 1;
}

.section-title {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 28px;
    letter-spacing: 3px;
    color: #fc4c02;
    border-bottom: 2px solid #fc4c02;
    padding-bottom: 6px;
    margin: 30px 0 16px;
}

.stSelectbox > div { background-color: #1a1a1a !important; }
div[data-testid="stSidebar"] { background-color: #111 !important; }
</style>
""", unsafe_allow_html=True)

PLOTLY_THEME = dict(
    plot_bgcolor="#0d0d0d",
    paper_bgcolor="#0d0d0d",
    font_color="#f0f0f0",
    colorway=["#fc4c02", "#ff8c00", "#ffb347", "#e63900"],
)

# ─── AUTENTICAÇÃO ─────────────────────────────────────────────────────────────
if not ACCESS_TOKEN:
    st.error("🔑 Token não encontrado! Verifique o arquivo .env")
    st.stop()

# ─── BUSCAR DADOS ─────────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def fetch_all_activities(token):
    all_activities = []
    page = 1
    while True:
        r = requests.get(
            "https://www.strava.com/api/v3/athlete/activities",
            headers={"Authorization": f"Bearer {token}"},
            params={"per_page": 50, "page": page}
        ).json()
        if not r:
            break
        all_activities.extend(r)
        page += 1
        if page > 6:
            break
    return all_activities

@st.cache_data(ttl=300)
def fetch_athlete(token):
    return requests.get(
        "https://www.strava.com/api/v3/athlete",
        headers={"Authorization": f"Bearer {token}"}
    ).json()

with st.spinner("Carregando seus dados do Strava..."):
    athlete = fetch_athlete(ACCESS_TOKEN)
    raw = fetch_all_activities(ACCESS_TOKEN)

if not raw:
    st.warning("Nenhuma atividade encontrada.")
    st.stop()

df = pd.DataFrame(raw)
df["distance_km"] = df["distance"] / 1000
df["duration_min"] = df["moving_time"] / 60
df["start_date"] = pd.to_datetime(df["start_date"])
df["ano"] = df["start_date"].dt.year
df["mes"] = df["start_date"].dt.month
df["dia"] = df["start_date"].dt.day
df["pace_min_km"] = df.apply(
    lambda r: r["duration_min"] / r["distance_km"] if r["distance_km"] > 0 else 0, axis=1
)

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"### 👤 {athlete.get('firstname','')} {athlete.get('lastname','')}")
    st.markdown(f"📍 {athlete.get('city','')}, {athlete.get('country','')}")
    st.divider()

    st.markdown("### 🎯 Filtros")

    anos = ["Todos"] + sorted(df["ano"].unique().tolist(), reverse=True)
    ano_sel = st.selectbox("Ano", anos)

    meses = ["Todos"] + list(range(1, 13))
    mes_sel = st.selectbox("Mês", meses, format_func=lambda x: x if x == "Todos" else datetime(2000, x, 1).strftime("%B"))

    tipos = ["Todos"] + sorted(df["type"].unique().tolist())
    tipo_sel = st.selectbox("Tipo de Atividade", tipos)

    dias = ["Todos"] + list(range(1, 32))
    dia_sel = st.selectbox("Dia", dias)

# ─── FILTRAR ──────────────────────────────────────────────────────────────────
dff = df.copy()
if ano_sel != "Todos":
    dff = dff[dff["ano"] == ano_sel]
if mes_sel != "Todos":
    dff = dff[dff["mes"] == mes_sel]
if dia_sel != "Todos":
    dff = dff[dff["dia"] == dia_sel]
if tipo_sel != "Todos":
    dff = dff[dff["type"] == tipo_sel]

# ─── HEADER ───────────────────────────────────────────────────────────────────
st.markdown("""
<h1 style='font-family:Bebas Neue; font-size:56px; letter-spacing:6px;
color:#fc4c02; margin-bottom:0;'>🔥 STRAVA DASHBOARD</h1>
<p style='color:#888; margin-top:0; font-size:14px;'>Seus dados. Sua performance. Sua história.</p>
""", unsafe_allow_html=True)

# ─── MÉTRICAS ─────────────────────────────────────────────────────────────────
pace_medio = dff["pace_min_km"].mean()
pace_fmt = f"{int(pace_medio)}:{int((pace_medio % 1)*60):02d}" if pace_medio > 0 else "—"

c1, c2, c3, c4 = st.columns(4)
cards = [
    (c1, "Total Atividades", len(dff), ""),
    (c2, "Distância Total (km)", f"{dff['distance_km'].sum():.1f}", ""),
    (c3, "Tempo Total", f"{dff['duration_min'].sum()/60:.1f}h", ""),
    (c4, "Pace Médio", pace_fmt + " /km", ""),
]
for col, label, value, _ in cards:
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """, unsafe_allow_html=True)

# ─── DISTÂNCIA ACUMULADA ──────────────────────────────────────────────────────
st.markdown('<div class="section-title">📈 DISTÂNCIA ACUMULADA</div>', unsafe_allow_html=True)

dff_sorted = dff.sort_values("start_date")
dff_sorted["dist_acum"] = dff_sorted["distance_km"].cumsum()

fig_acum = go.Figure()
# rótulo apenas no último ponto de cada mês
dff_sorted["mes_ref"] = dff_sorted["start_date"].dt.to_period("M")
ultimo_por_mes = dff_sorted.groupby("mes_ref")["start_date"].transform("max")
labels = [
    f"{v:.0f} km" if d == u else ""
    for d, u, v in zip(dff_sorted["start_date"], ultimo_por_mes, dff_sorted["dist_acum"])
]

fig_acum.add_trace(go.Scatter(
    x=dff_sorted["start_date"], y=dff_sorted["dist_acum"],
    mode="lines", fill="tozeroy",
    line=dict(color="#fc4c02", width=3),
    fillcolor="rgba(252,76,2,0.15)",
    name="Distância acumulada",
    
))

fig_acum.update_layout(**PLOTLY_THEME, height=300, margin=dict(t=30, b=10))
fig_acum.update_xaxes(visible=True, showgrid=False, dtick="M1", tickformat="%b %Y")
fig_acum.update_yaxes(visible=True, showgrid=True)

st.plotly_chart(fig_acum, use_container_width=True)

# ─── LINHA 2: PIZZA + BARRAS ──────────────────────────────────────────────────
col_a, col_b = st.columns(2)

with col_a:
    st.markdown('<div class="section-title">🏃 TIPOS DE ATIVIDADE</div>', unsafe_allow_html=True)
    tipo_count = dff["type"].value_counts().reset_index()
    tipo_count.columns = ["type", "count"]
    fig_pie = px.pie(tipo_count, names="type", values="count",
                     color_discrete_sequence=["#fc4c02","#ff8c00","#ffb347","#e63900","#cc3300"])
    fig_pie.update_layout(**PLOTLY_THEME, height=300, margin=dict(t=10, b=10))
    fig_pie.update_traces(textfont_color="white")
    st.plotly_chart(fig_pie, use_container_width=True)

with col_b:
    st.markdown('<div class="section-title">📊 KM POR MÊS</div>', unsafe_allow_html=True)
    meses_ordem = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    dff["mes_num"] = dff["start_date"].dt.month
    dff["mes_label"] = dff["start_date"].dt.strftime("%b")
    km_mes = dff.groupby(["mes_num","mes_label"])["distance_km"].sum().reset_index()
    km_mes = km_mes.sort_values("mes_num")
    fig_bar = px.bar(km_mes, x="mes_label", y="distance_km",
                     color_discrete_sequence=["#fc4c02"],
                     text=km_mes["distance_km"].round(1).astype(str) + " km",
                     category_orders={"mes_label": meses_ordem})
    fig_bar.update_traces(textposition="outside", textfont=dict(color="white", size=11))
    fig_bar.update_layout(**PLOTLY_THEME, height=300, margin=dict(t=30, b=10),
                          xaxis_title="", yaxis_title="",
                          yaxis=dict(visible=False))
    st.plotly_chart(fig_bar, use_container_width=True)

# ─── HEATMAP DE ATIVIDADES ────────────────────────────────────────────────────
st.markdown('<div class="section-title">🗓️ FREQUÊNCIA POR DIA DA SEMANA</div>', unsafe_allow_html=True)

dff["weekday"] = dff["start_date"].dt.day_name()
dff["hour"] = dff["start_date"].dt.hour
dias_ordem = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
heat_data = dff.groupby(["weekday","hour"]).size().reset_index(name="count")
heat_pivot = heat_data.pivot(index="weekday", columns="hour", values="count").reindex(dias_ordem).fillna(0)

fig_heat = go.Figure(go.Heatmap(
    z=heat_pivot.values,
    x=[f"{h}h" for h in heat_pivot.columns],
    y=["Seg","Ter","Qua","Qui","Sex","Sáb","Dom"],
    colorscale=[[0,"#1a1a1a"],[0.5,"#fc4c02"],[1,"#ffb347"]],
    showscale=False
))
fig_heat.update_layout(**PLOTLY_THEME, height=250, margin=dict(t=10, b=10))
st.plotly_chart(fig_heat, use_container_width=True)

# ─── TABELA ÚLTIMAS ATIVIDADES ────────────────────────────────────────────────
st.markdown('<div class="section-title">📋 ÚLTIMAS ATIVIDADES</div>', unsafe_allow_html=True)

tabela = dff[["start_date","name","type","distance_km","duration_min","pace_min_km"]].copy()
tabela["start_date"] = tabela["start_date"].dt.strftime("%d/%m/%Y")
tabela["distance_km"] = tabela["distance_km"].round(2)
tabela["duration_min"] = tabela["duration_min"].round(1)
tabela["pace_min_km"] = tabela["pace_min_km"].apply(
    lambda x: f"{int(x)}:{int((x%1)*60):02d}" if x > 0 else "—"
)
tabela.columns = ["Data","Atividade","Tipo","Distância (km)","Duração (min)","Pace (min/km)"]
st.dataframe(tabela.head(20), use_container_width=True, hide_index=True)