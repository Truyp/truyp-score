import streamlit as st
import requests
import pandas as pd
import json
import os
from datetime import datetime

st.set_page_config(page_title="Truyp Score", page_icon="⚽", layout="wide")

# --- GERENCIAMENTO DE USUÁRIOS (MÁXIMO 5) ---
ARQUIVO_USUARIOS = "usuarios.json"
LIMITE_USUARIOS = 5

USUARIOS_INICIAIS = {
    "admin": "1234"
}

def carregar_usuarios():
    if os.path.exists(ARQUIVO_USUARIOS):
        with open(ARQUIVO_USUARIOS, "r") as f:
            return json.load(f)
    return USUARIOS_INICIAIS.copy()

def salvar_usuario(novo_user, nova_senha):
    usuarios = carregar_usuarios()
    if len(usuarios) >= LIMITE_USUARIOS:
        return False, "Limite máximo de 5 usuários atingido."
    if novo_user in usuarios:
        return False, "Este nome de usuário já existe."
    if not novo_user or not nova_senha:
        return False, "Preencha usuário e senha."
    
    usuarios[novo_user] = nova_senha
    with open(ARQUIVO_USUARIOS, "w") as f:
        json.dump(usuarios, f)
    return True, "Cadastro realizado com sucesso! Você já pode entrar."

# --- CONFIGURAÇÃO DA API (URL OFICIAL V3) ---
API_KEY = "564651f9fa80d6ee58eb7b41bc374e1a"
HEADERS = {"x-apisports-key": API_KEY}
BASE_URL = "https://api-sports.io"

# --- CONTROLE DE SESSÃO ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.usuario_atual = ""

# ==========================================
# TELA DE LOGIN E CADASTRO (FUNDO GRAMADO)
# ==========================================
if not st.session_state.autenticado:
    st.markdown("""
    <style>
        .stApp {
            background-image: linear-gradient(rgba(0, 35, 10, 0.55), rgba(0, 25, 5, 0.70)), 
                              url("https://unsplash.com");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
            color: #ffffff;
        }
        .stApp label, .stApp h1, .stApp p, .stApp span {
            color: #ffffff !important;
            text-shadow: 1px 1px 3px rgba(0,0,0,0.8);
        }
        div[data-baseweb="input"] {
            background-color: #ffffff !important;
            border-radius: 6px !important;
            border: 1px solid #cccccc !important;
        }
        div[data-baseweb="input"] input {
            background-color: #ffffff !important;
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
            text-shadow: none !important;
        }
        div[data-baseweb="input"] button svg {
            fill: #333333 !important;
        }
        div.stButton > button {
            background-color: #d90429 !important;
            color: #ffffff !important;
            border: none !important;
            font-weight: bold !important;
            border-radius: 6px !important;
            padding: 0.5rem 1rem !important;
            box-shadow: 0px 4px 10px rgba(0,0,0,0.4);
        }
        div.stButton > button:hover {
            background-color: #ef233c !important;
            color: #ffffff !important;
        }
        button[data-baseweb="tab"] {
            color: #ffffff !important;
        }
    </style>
    """, unsafe_allow_html=True)

    st.title("⚽ Truyp Score")
    usuarios_cadastrados = carregar_usuarios()
    vagas_restantes = LIMITE_USUARIOS - len(usuarios_cadastrados)
    
    col1, _ = st.columns([1, 1.5])
    with col1:
        aba_login, aba_cadastro = st.tabs(["🔑 Entrar", f"📝 Criar Conta ({vagas_restantes} vagas)"])
        
        with aba_login:
            usuario = st.text_input("Usuário", key="login_user")
            senha = st.text_input("Senha", type="password", key="login_pass")
            if st.button("Entrar", use_container_width=True):
                if usuario in usuarios_cadastrados and usuarios_cadastrados[usuario] == senha:
                    st.session_state.autenticado = True
                    st.session_state.usuario_atual = usuario
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos.")
                    
        with aba_cadastro:
            if vagas_restantes <= 0:
                st.warning("🔒 Todas as 5 vagas de acesso já foram preenchidas.")
            else:
                st.caption(f"Restam **{vagas_restantes}** vaga(s) disponível(is).")
                novo_user = st.text_input("Escolha um Usuário", key="cad_user").strip()
                nova_senha = st.text_input("Crie uma Senha", type="password", key="cad_pass").strip()
                if st.button("Cadastrar e Liberar Acesso", use_container_width=True):
                    sucesso, msg = salvar_usuario(novo_user, nova_senha)
                    if sucesso:
                        st.success(msg)
                    else:
                        st.error(msg)
    st.stop()

# ==========================================
# ESTILO DO PAINEL INTERNO (DARK MODE)
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #0e1117; color: #fafafa; }
</style>
""", unsafe_allow_html=True)

# --- FUNÇÃO SEGURA DE REQUISIÇÃO ---
def consultar_api(endpoint):
    if API_KEY == "COLE_SUA_API_KEY_AQUI" or not API_KEY.strip():
        return [], "Você ainda não colou sua API_KEY no código (linha 39)."
    try:
        resp = requests.get(f"{BASE_URL}/{endpoint}", headers=HEADERS, timeout=15)
        if resp.status_code != 200:
            return [], f"Erro HTTP {resp.status_code} ao conectar na API."
        dados = resp.json()
        if dados.get("errors"):
            return [], f"Aviso da API-Football: {dados['errors']}"
        return dados.get("response", []), None
    except Exception as e:
        return [], f"Falha na leitura dos dados: {str(e)}"

@st.cache_data(ttl=21600)
def buscar_jogos_do_dia():
    hoje = datetime.now().strftime("%Y-%m-%d")
    return consultar_api(f"fixtures?date={hoje}")

@st.cache_data(ttl=120)
def buscar_jogos_ao_vivo():
    return consultar_api("fixtures?live=all")

@st.cache_data(ttl=180)
def buscar_estatisticas_jogo(fixture_id):
    return consultar_api(f"fixtures/statistics?fixture={fixture_id}")

# --- PAINEL PRINCIPAL ---
col_titulo, col_sair = st.columns([5, 1])
with col_titulo:
    st.title("⚽ Truyp Score")
    st.caption(f"Bem-vindo, **{st.session_state.usuario_atual}** | Cache ativo: Ao vivo (2 min) e Grade (6h).")
with col_sair:
    st.write("")
    if st.button("Sair"):
        st.session_state.autenticado = False
        st.rerun()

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

    jogos_live, erro_live = buscar_jogos_ao_vivo()
    if erro_live:
        st.error(erro_live)
    else:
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
                stats, erro_stats = buscar_estatisticas_jogo(mapa_ids[jogo_escolhido])
                if erro_stats:
                    st.error(erro_stats)
                elif len(stats) == 2:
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
    jogos_dia, erro_dia = buscar_jogos_do_dia()
    if erro_dia:
        st.error(erro_dia)
    elif jogos_dia:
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
        st.warning("Nenhum jogo encontrado na grade de hoje.")
