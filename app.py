import streamlit as st
import requests
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="Truyp Score", page_icon="⚽", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #fafafa; }
</style>
""", unsafe_allow_html=True)

# --- CONTROLE DE ACESSO (5 USUÁRIOS) ---
USUARIOS_PERMITIDOS = {
    "admin": "1234",
    "user2": "senha2",
    "user3": "senha3",
    "user4": "senha4",
    "user5": "senha5"
}

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if not st.session_state.autenticado:
    st.title("🔒 Truyp Score — Acesso Restrito")
    col1, _ = st.columns([1, 2])
    with col1:
        usuario = st.text_input("Usuário")
        senha = st.text_input("Senha", type="password")
        if st.button("Entrar"):
            if usuario in USUARIOS_PERMITIDOS and USUARIOS_PERMITIDOS[usuario] == senha:
                st.session_state.autenticado = True
                st.rerun()
            else:
                st.error("Usuário ou senha incorretos.")
    st.stop()

# --- CONFIGURAÇÃO DA API ---
API_KEY = "564651f9fa80d6ee58eb7b41bc374e1a"
HEADERS = {"x-apisports-key": API_KEY}
BASE_URL = "https://api-sports.io"

@st.cache_data(ttl=21600)
def buscar_jogos_do_dia():
    hoje = datetime.now().strftime("%Y-%m-%d")
    res = requests.get(f"{BASE_URL}/fixtures?date={hoje}", headers=HEADERS).json()
    return res.get("response", [])

@st.cache_data(ttl=120)
def buscar_jogos_ao_vivo():
    res = requests.get(f"{BASE_URL}/fixtures?live=all", headers=HEADERS).json()
    return res.get("response", [])

@st.cache_data(ttl=180)
def buscar_estatisticas_jogo(fixture_id):
    res = requests.get(f"{BASE_URL}/fixtures/statistics?fixture={fixture_id}", headers=HEADERS).json()
    return res.get("response", [])

# --- PAINEL PRINCIPAL ---
st.title("⚽ Truyp Score")
st.caption("Scanner Ao Vivo & Análise Pré-Jogo | Cache ativo: Ao vivo (2 min) e Grade do dia (6h).")

aba_live, aba_pre = st.tabs(["🔴 Scanner Ao Vivo", "📊 Jogos do Dia (Pré)"])

with aba_live:
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        min_min = st.number_input("Minuto Mínimo", 0, 90, 10)
    with col2:
        min_max = st.number_input("Minuto Máximo", 0, 90, 85)
    with col3:
        cenario = st.selectbox("Cenário de Placar", ["Todos", "Empate", "Diferença de 1 Gol"])
    with col4:
        st.write("")
        st.write("")
        if st.button("🔄 Atualizar Agora"):
            buscar_jogos_ao_vivo.clear()

    jogos_live = buscar_jogos_ao_vivo()
    filtrados = []
    mapa_ids = {}

    for j in jogos_live:
        minuto = j["fixture"]["status"]["elapsed"] or 0
        gc = j["goals"]["home"] or 0
        gf = j["goals"]["away"] or 0
        diff = abs(gc - gf)

        if not (min_min <= minuto <= min_max):
            continue
        if cenario == "Empate" and diff != 0:
            continue
        if cenario == "Diferença de 1 Gol" and diff != 1:
            continue

        nome_jogo = f"{j['teams']['home']['name']} {gc}x{gf} {j['teams']['away']['name']} ({minuto}')"
        mapa_ids[nome_jogo] = j["fixture"]["id"]
        filtrados.append({
            "Min": f"{minuto}'",
            "Liga": j["league"]["name"],
            "Mandante": j["teams"]["home"]["name"],
            "Placar": f"{gc} - {gf}",
            "Visitante": j["teams"]["away"]["name"]
        })

    st.write(f"**Partidas no filtro:** {len(filtrados)}")
    if filtrados:
        st.dataframe(pd.DataFrame(filtrados), use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("🔍 Raio-X Estatístico (Sob Demanda)")
        st.caption("Selecione uma partida para puxar escanteios, chutes e ataques (consome 1 req da cota).")
        jogo_escolhido = st.selectbox("Escolha o jogo:", list(mapa_ids.keys()))
        if st.button("Carregar Estatísticas da Partida"):
            stats = buscar_estatisticas_jogo(mapa_ids[jogo_escolhido])
            if len(stats) == 2:
                c1, c2 = st.columns(2)
                for idx, col in enumerate([c1, c2]):
                    with col:
                        st.markdown(f"**{stats[idx]['team']['name']}**")
                        for item in stats[idx]["statistics"]:
                            if item["type"] in ["Shots on Goal", "Total Shots", "Corner Kicks", "Ball Possession", "Yellow Cards"]:
                                st.write(f"{item['type']}: **{item['value'] or 0}**")
            else:
                st.warning("Estatísticas detalhadas indisponíveis para esta liga.")
    else:
        st.info("Nenhum jogo ao vivo corresponde aos filtros atuais.")

with aba_pre:
    jogos_dia = buscar_jogos_do_dia()
    if jogos_dia:
        ligas = sorted(list(set([j["league"]["name"] for j in jogos_dia])))
        liga_filtro = st.selectbox("Campeonato", ["Todas"] + ligas)
        lista_pre = []
        for j in jogos_dia:
            if liga_filtro != "Todas" and j["league"]["name"] != liga_filtro:
                continue
            hora = datetime.fromisoformat(j["fixture"]["date"]).strftime("%H:%M")
            lista_pre.append({
                "Hora": hora,
                "Liga": j["league"]["name"],
                "Casa": j["teams"]["home"]["name"],
                "Fora": j["teams"]["away"]["name"],
                "Status": j["fixture"]["status"]["short"]
            })
        st.dataframe(pd.DataFrame(lista_pre), use_container_width=True, hide_index=True)
    else:
        st.warning("Grade indisponível ou limite diário atingido.")
