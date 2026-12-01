import uuid
import unicodedata
import os

import requests
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

# Configuração da página
st.set_page_config(
    page_title="Chatbot Local",
    page_icon=(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<defs><linearGradient id="brand" x1="0" y1="0" x2="1" y2="1">'
        '<stop stop-color="#176c70"/><stop offset="1" stop-color="#218b81"/>'
        '</linearGradient></defs>'
        '<rect width="64" height="64" rx="15" fill="url(#brand)"/>'
        '<path d="M32 13v38M13 32h38M18.5 18.5l27 27M45.5 18.5l-27 27" '
        'stroke="#f5fffc" stroke-linecap="round" stroke-width="4"/>'
        '</svg>'
    ),
    layout="wide",
    initial_sidebar_state="auto",
)

try:
    SECRET_API_URL = st.secrets.get("CHATBOT_API_URL", "")
except StreamlitSecretNotFoundError:
    SECRET_API_URL = ""

API_URL = (
    os.getenv("CHATBOT_API_URL")
    or SECRET_API_URL
    or "http://127.0.0.1:8000"
).rstrip("/")
HISTORY_REQUEST_TIMEOUT = (5, 90)


def iniciar_conversa_nova() -> None:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.mensagens = []
    st.session_state.pergunta_pendente = None
    st.session_state.confirmacao_pendente = None
    st.session_state.desambiguacao_pendente = None


def normalizar_busca(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(
        caractere for caractere in texto
        if not unicodedata.combining(caractere)
    )


def conversa_corresponde(dados: dict, consulta: str) -> bool:
    termos = normalizar_busca(consulta.strip()).split()
    if not termos:
        return True

    conteudo = [dados.get("titulo", "")]
    conteudo.extend(
        mensagem.get("content", "")
        for mensagem in dados.get("mensagens", [])
        if isinstance(mensagem, dict)
    )
    historico_normalizado = normalizar_busca(
        " ".join(texto for texto in conteudo if isinstance(texto, str))
    )
    return all(termo in historico_normalizado for termo in termos)


def formatar_conversa(titulo: str, mensagens: list[dict], formato: str) -> str:
    linhas = [f"# {titulo}"] if formato == "md" else [titulo, "=" * len(titulo)]
    rotulos = {"user": "Você", "assistant": "Assistente"}

    for mensagem in mensagens:
        autor = rotulos.get(mensagem.get("role"), mensagem.get("role", "Mensagem"))
        conteudo = mensagem.get("content", "")
        if formato == "md":
            linhas.extend((f"## {autor}", "", conteudo, ""))
        else:
            linhas.extend((f"{autor}:", conteudo, ""))

    return "\n".join(linhas).rstrip() + "\n"


@st.dialog("Confirmar exclusão")
def confirmar_exclusao_conversa(session_id: str) -> None:
    st.warning("Tem certeza de que deseja apagar esta conversa? Esta ação não pode ser desfeita.")
    coluna_confirmar, coluna_cancelar = st.columns(2)

    if coluna_confirmar.button(
        "Sim, apagar",
        type="primary",
        width="stretch",
    ):
        try:
            resposta = requests.delete(
                f"{API_URL}/historicos/{session_id}",
                timeout=5,
            )
            resposta.raise_for_status()
            if st.session_state.session_id == session_id:
                iniciar_conversa_nova()
            st.session_state.conversa_para_apagar = None
            st.rerun()
        except requests.RequestException as erro:
            st.error(f"Não foi possível apagar a conversa: {erro}")

    if coluna_cancelar.button("Cancelar", width="stretch"):
        st.session_state.conversa_para_apagar = None
        st.rerun()


# --- Identidade visual ---
st.markdown("""
<style>
    :root {
        --forest: #173d32;
        --lime: #d7f59b;
    }

    [data-testid="stMainMenuItem-theme-System"] {
        display: none !important;
    }

    .stApp {
        background-color: light-dark(#f2f5f7, #0b1019);
        background-image:
            radial-gradient(
                ellipse at 82% 0%,
                light-dark(rgba(31, 153, 145, 0.12), rgba(54, 190, 169, 0.13)),
                transparent 34rem
            ),
            linear-gradient(
                180deg,
                light-dark(#f8fafb, #0d121c),
                light-dark(#edf1f4, #111723)
            );
        background-attachment: fixed;
        color: inherit;
    }

    [data-testid="stBottomBlockContainer"] {
        background: linear-gradient(
            180deg,
            transparent 0%,
            light-dark(rgba(237, 241, 244, 0.94), rgba(11, 16, 25, 0.92)) 18%,
            light-dark(#edf1f4, #111723) 100%
        ) !important;
    }

    [data-testid="stBottom"] > div:has([data-testid="stChatInput"]) {
        background: transparent !important;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1240px;
        padding: 2.1rem clamp(1.25rem, 4vw, 3.5rem) 7rem;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stAppDeployButton"] {
        display: none;
    }

    [data-testid="stSidebar"] {
        background:
            radial-gradient(
                ellipse at 12% 0%,
                light-dark(rgba(31, 153, 145, 0.09), rgba(54, 190, 169, 0.1)),
                transparent 28rem
            ),
            linear-gradient(
                165deg,
                light-dark(#f8fafb, #111a25) 0%,
                light-dark(#edf2f5, #0d121c) 100%
            );
        border-right: 1px solid color-mix(in srgb, CanvasText 12%, transparent);
    }

    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding: 1.4rem 1rem 1.6rem;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: CanvasText;
    }

    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 0.85rem;
        margin: 0.25rem 0 1.2rem;
        padding: 0.85rem;
        border: 1px solid color-mix(in srgb, CanvasText 9%, transparent);
        border-radius: 20px;
        background:
            radial-gradient(
                circle at 100% 0%,
                light-dark(rgba(31, 153, 145, 0.12), rgba(54, 190, 169, 0.13)),
                transparent 55%
            ),
            linear-gradient(
                135deg,
                light-dark(#ffffff, #17212d),
                light-dark(#f0f4f6, #121a27)
            );
        box-shadow: 0 10px 24px light-dark(rgba(23, 45, 64, 0.06), rgba(0, 0, 0, 0.18));
    }

    .sidebar-mark {
        display: grid;
        flex: 0 0 44px;
        width: 44px;
        height: 44px;
        place-items: center;
        border: 1px solid light-dark(rgba(32, 132, 125, 0.24), rgba(103, 230, 198, 0.24));
        border-radius: 15px;
        background: linear-gradient(
            145deg,
            light-dark(#218b81, #205d58),
            light-dark(#176c70, #143f49)
        );
        color: #effbf7;
        font-size: 1.35rem;
        box-shadow: 0 5px 12px light-dark(rgba(23, 45, 64, 0.14), rgba(0, 0, 0, 0.2));
    }

    .sidebar-brand strong {
        display: block;
        color: CanvasText;
        font-size: 0.98rem;
        font-weight: 700;
        letter-spacing: -0.035em;
    }

    .sidebar-brand span {
        display: block;
        margin-top: 0.22rem;
        color: color-mix(in srgb, CanvasText 62%, transparent);
        font-size: 0.64rem;
        letter-spacing: 0.11em;
        text-transform: uppercase;
    }

    .sidebar-section {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin: 1rem 0 0.65rem;
        color: color-mix(in srgb, CanvasText 68%, transparent) !important;
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.13em;
        text-transform: uppercase;
    }

    .sidebar-count {
        display: grid;
        min-width: 22px;
        height: 22px;
        place-items: center;
        padding: 0 0.4rem;
        border: 1px solid color-mix(in srgb, CanvasText 10%, transparent);
        border-radius: 999px;
        background: color-mix(in srgb, CanvasText 5%, transparent);
        color: color-mix(in srgb, CanvasText 76%, transparent);
        font-size: 0.65rem;
        letter-spacing: 0;
    }

    [data-testid="stSidebar"] hr {
        border-color: color-mix(in srgb, CanvasText 14%, transparent);
        margin: 1rem 0;
    }

    [data-testid="stSidebar"] button {
        min-height: 44px;
        border: 1px solid color-mix(in srgb, CanvasText 14%, transparent);
        border-radius: 14px;
        background: color-mix(in srgb, CanvasText 5%, transparent);
        color: CanvasText;
        transition: background 160ms ease, border-color 160ms ease, color 160ms ease, transform 160ms ease;
    }

    [data-testid="stSidebar"] button:hover {
        border-color: color-mix(in srgb, light-dark(#16867f, #55cbb4) 48%, CanvasText);
        background: color-mix(in srgb, CanvasText 10%, transparent);
        color: CanvasText;
        transform: translateY(-1px);
    }

    [data-testid="stSidebar"] .st-key-new_conversation button[kind="primary"] {
        min-height: 46px;
        border-color: light-dark(#176c70, #205d58);
        border-radius: 15px;
        background: linear-gradient(
            110deg,
            light-dark(#176c70, #205d58),
            light-dark(#218b81, #26766c)
        );
        color: #fff;
        font-weight: 700;
        box-shadow: 0 8px 18px light-dark(rgba(23, 45, 64, 0.14), rgba(0, 0, 0, 0.2));
    }

    [data-testid="stSidebar"] .st-key-new_conversation button[kind="primary"] p {
        color: #fff !important;
    }

    [data-testid="stSidebar"] .st-key-new_conversation button[kind="primary"]:hover {
        border-color: light-dark(#135e64, #287d71);
        background: linear-gradient(
            110deg,
            light-dark(#135e64, #287d71),
            light-dark(#1a7d79, #32927e)
        );
        color: #fff;
        box-shadow: 0 10px 22px light-dark(rgba(23, 45, 64, 0.18), rgba(0, 0, 0, 0.25));
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {
        gap: 0;
        flex-wrap: nowrap !important;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        min-width: 0;
        padding: 0;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-select_"]) {
        overflow: hidden;
        margin-bottom: 0.35rem;
        border: 1px solid color-mix(in srgb, CanvasText 10%, transparent);
        border-radius: 14px;
        background: color-mix(in srgb, CanvasText 3%, transparent);
        transition: border-color 160ms ease, background 160ms ease, box-shadow 160ms ease;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-select_"] button[kind="primary"]) {
        border-color: color-mix(in srgb, light-dark(#16867f, #55cbb4) 40%, CanvasText 10%);
        background: color-mix(in srgb, light-dark(#16867f, #55cbb4) 10%, Canvas);
        box-shadow: inset 3px 0 0 light-dark(#16867f, #55cbb4);
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-select_"]) button {
        min-height: 40px;
        border: 0 !important;
        border-radius: 0;
        background: transparent !important;
        transform: none;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-select_"]) button:hover {
        background: color-mix(in srgb, CanvasText 8%, transparent) !important;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"]:has([class*="st-key-select_"] button[kind="primary"]) [class*="st-key-select_"] button p {
        color: CanvasText !important;
        font-weight: 650;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] button p {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child button {
        width: 100%;
        border-left: 1px solid color-mix(in srgb, CanvasText 10%, transparent) !important;
        color: color-mix(in srgb, CanvasText 46%, #c76559);
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child button p {
        color: color-mix(in srgb, CanvasText 46%, #c76559) !important;
        text-align: center;
    }

    [data-testid="stSidebar"] input {
        min-height: 44px;
        border: 1px solid color-mix(in srgb, CanvasText 12%, transparent);
        border-radius: 14px;
        background: color-mix(in srgb, Canvas 92%, CanvasText 8%);
        color: CanvasText;
        transition: border-color 160ms ease, box-shadow 160ms ease;
    }

    [data-testid="stSidebar"] input:focus {
        border-color: color-mix(in srgb, light-dark(#16867f, #55cbb4) 70%, CanvasText);
        box-shadow: 0 0 0 3px color-mix(in srgb, light-dark(#16867f, #55cbb4) 18%, transparent);
    }

    [data-testid="stSidebar"] input::placeholder {
        color: color-mix(in srgb, CanvasText 58%, transparent);
    }

    [data-testid="stSidebar"] [data-testid="stExpander"] {
        margin-top: 0.55rem;
        border: 1px solid color-mix(in srgb, CanvasText 11%, transparent);
        border-radius: 15px;
        background: color-mix(in srgb, CanvasText 3%, transparent);
        box-shadow: 0 4px 12px light-dark(rgba(23, 45, 64, 0.035), rgba(0, 0, 0, 0.12));
        transition: border-color 160ms ease, background 160ms ease;
    }

    [data-testid="stSidebar"] [data-testid="stExpander"]:hover {
        border-color: color-mix(in srgb, light-dark(#16867f, #55cbb4) 32%, CanvasText 10%);
        background: color-mix(in srgb, CanvasText 5%, transparent);
    }

    .hero-card {
        position: relative;
        display: flex;
        min-height: 270px;
        align-items: center;
        justify-content: space-between;
        gap: 2rem;
        overflow: hidden;
        padding: clamp(1.7rem, 4vw, 3rem);
        border: 1px solid light-dark(rgba(25, 49, 70, 0.1), rgba(255, 255, 255, 0.1));
        border-radius: 28px;
        background:
            radial-gradient(
                circle at 82% 22%,
                light-dark(rgba(74, 175, 177, 0.2), rgba(72, 196, 177, 0.16)),
                transparent 17rem
            ),
            linear-gradient(
                125deg,
                light-dark(#fbfdfd, #132128) 0%,
                light-dark(#f5f8fa, #111923) 56%,
                light-dark(#eaf0f6, #151927) 100%
            );
        box-shadow: 0 22px 60px light-dark(rgba(23, 45, 64, 0.14), rgba(0, 0, 0, 0.28));
    }

    .hero-card::after {
        position: absolute;
        right: -5rem;
        bottom: -11rem;
        width: 24rem;
        height: 24rem;
        border: 1px solid light-dark(rgba(37, 145, 151, 0.16), rgba(111, 220, 207, 0.14));
        border-radius: 50%;
        box-shadow:
            0 0 0 2.2rem light-dark(rgba(37, 145, 151, 0.035), rgba(111, 220, 207, 0.035)),
            0 0 0 4.4rem light-dark(rgba(37, 145, 151, 0.025), rgba(111, 220, 207, 0.025));
        content: "";
        pointer-events: none;
    }

    .hero-copy,
    .hero-stat {
        position: relative;
        z-index: 1;
    }

    .hero-copy {
        max-width: 690px;
    }

    .hero-kicker {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        margin-bottom: 1.15rem;
        color: light-dark(#087f78, #67e6c6);
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.15em;
        text-transform: uppercase;
    }

    .hero-kicker span {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: light-dark(#0a9c8b, #67e6c6);
        box-shadow: 0 0 14px light-dark(rgba(10, 156, 139, 0.45), rgba(103, 230, 198, 0.65));
    }

    .hero-title {
        max-width: 680px;
        margin: 0;
        color: light-dark(#142337, #fff) !important;
        font-family: Georgia, "Times New Roman", serif;
        font-size: clamp(2.4rem, 5vw, 4.35rem);
        font-weight: 400;
        letter-spacing: -0.055em;
        line-height: 0.98;
    }

    .hero-gradient-line {
        display: inline-block;
        background: linear-gradient(
            105deg,
            light-dark(#13253b, #fbfcff) 0%,
            light-dark(#2b5361, #dce9f2) 55%,
            light-dark(#168e83, #a5e5d2) 100%
        );
        background-clip: text;
        -webkit-background-clip: text;
        color: transparent !important;
        -webkit-text-fill-color: transparent;
    }

    .hero-card .hero-title em {
        font-weight: 400;
    }

    .hero-card a,
    .welcome-flow a {
        display: none;
    }

    .hero-description {
        max-width: 540px;
        margin: 1.2rem 0 0;
        color: light-dark(#52667a, #c2ccd8);
        font-size: 0.96rem;
        line-height: 1.7;
    }

    .hero-stat {
        flex: 0 0 215px;
        padding: 1.25rem;
        border: 1px solid light-dark(rgba(26, 50, 72, 0.13), rgba(255, 255, 255, 0.16));
        border-radius: 18px;
        background: light-dark(rgba(255, 255, 255, 0.62), rgba(9, 18, 30, 0.38));
        backdrop-filter: blur(12px);
    }

    .hero-stat-label,
    .hero-stat-foot {
        color: light-dark(#63768a, #c2ccd8);
        font-size: 0.65rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
    }

    .hero-stat-number {
        margin: 0.55rem 0 0.8rem;
        color: light-dark(#142337, #fff);
        font-size: 2.6rem;
        font-weight: 600;
        letter-spacing: -0.07em;
        line-height: 1;
    }

    .hero-stat-number small {
        color: light-dark(#087f78, #bceecf);
        font-size: 1rem;
        letter-spacing: 0;
    }

    .hero-progress {
        height: 5px;
        overflow: hidden;
        border-radius: 99px;
        background: light-dark(rgba(23, 45, 64, 0.12), rgba(255, 255, 255, 0.14));
    }

    .hero-progress span {
        display: block;
        height: 100%;
        border-radius: inherit;
        background: linear-gradient(90deg, #36c7a6, #8bdc9a);
    }

    .hero-stat-foot {
        display: flex;
        justify-content: space-between;
        margin-top: 0.65rem;
        color: light-dark(#52667a, #c2ccd8);
        font-weight: 500;
        letter-spacing: 0.02em;
        text-transform: none;
    }

    .welcome-section {
        margin: 2rem 0 1.5rem;
    }

    .welcome-kicker {
        color: inherit;
        font-size: 0.67rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        opacity: 0.68;
        text-transform: uppercase;
    }

    .welcome-heading {
        margin: 0.4rem 0 0.35rem;
        color: inherit;
        font-family: Georgia, "Times New Roman", serif;
        font-size: 1.7rem;
        letter-spacing: -0.035em;
    }

    .welcome-description {
        margin: 0 0 1.1rem;
        color: inherit;
        font-size: 0.86rem;
        line-height: 1.55;
        opacity: 0.72;
    }

    .welcome-flow {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        border-top: 1px solid color-mix(in srgb, currentColor 16%, transparent);
        border-bottom: 1px solid color-mix(in srgb, currentColor 16%, transparent);
    }

    .welcome-step {
        display: flex;
        min-width: 0;
        align-items: flex-start;
        gap: 0.8rem;
        padding: 1.2rem 1rem 1.2rem 0;
    }

    .welcome-step + .welcome-step {
        padding-left: 1.1rem;
        border-left: 1px solid color-mix(in srgb, currentColor 16%, transparent);
    }

    .welcome-number {
        display: grid;
        flex: 0 0 32px;
        width: 32px;
        height: 32px;
        place-items: center;
        border-radius: 50%;
        background: color-mix(in srgb, currentColor 10%, transparent);
        color: inherit;
        font-size: 0.72rem;
        font-weight: 700;
    }

    .welcome-step h3 {
        margin: 0.1rem 0 0.35rem;
        color: inherit;
        font-size: 0.9rem;
        font-weight: 700;
    }

    .welcome-step p {
        margin: 0;
        color: inherit;
        font-size: 0.78rem;
        line-height: 1.55;
        opacity: 0.72;
    }

    .medidor-box {
        display: none;
    }

    [data-testid="stChatMessage"] {
        margin: 0.65rem 0;
        padding: 1rem 1.15rem;
        border: 1px solid color-mix(in srgb, currentColor 14%, transparent);
        border-radius: 18px;
        background: color-mix(in srgb, currentColor 5%, transparent);
        box-shadow: 0 5px 18px rgba(34, 55, 42, 0.035);
    }

    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {
        overflow-wrap: anywhere;
        color: inherit;
        line-height: 1.7;
    }

    [data-testid="stChatInput"] {
        border: 1px solid color-mix(in srgb, CanvasText 18%, transparent);
        border-radius: 18px;
        background: light-dark(rgba(248, 250, 251, 0.92), rgba(17, 26, 37, 0.94));
        box-shadow: 0 12px 35px light-dark(rgba(23, 45, 64, 0.1), rgba(0, 0, 0, 0.28));
        transition: border-color 160ms ease, box-shadow 160ms ease;
    }

    [data-testid="stChatInput"]:focus-within {
        border-color: light-dark(#218b81, #55cbb4);
        box-shadow:
            0 0 0 3px color-mix(in srgb, light-dark(#218b81, #55cbb4) 18%, transparent),
            0 12px 35px light-dark(rgba(23, 45, 64, 0.12), rgba(0, 0, 0, 0.3));
    }

    [data-testid="stChatInput"] > div {
        border-radius: inherit;
        border: 0 !important;
        background: light-dark(#f8fafb, #111a25) !important;
    }

    [data-testid="stChatInput"] textarea {
        color: CanvasText;
    }

    [data-testid="stChatInput"] textarea::placeholder {
        color: color-mix(in srgb, CanvasText 58%, transparent);
    }

    [data-testid="stChatInput"] button {
        border-radius: 12px;
        background: linear-gradient(
            135deg,
            light-dark(#176c70, #205d58),
            light-dark(#218b81, #26766c)
        );
        color: #fff;
        transition: filter 160ms ease, transform 160ms ease;
    }

    [data-testid="stChatInput"] button:hover:not(:disabled) {
        filter: brightness(1.12);
        transform: translateY(-1px);
    }

    [data-testid="stMain"] button,
    [data-testid="stMain"] [data-testid="stDownloadButton"] button,
    [data-testid="stMain"] [data-testid="stLinkButton"] a {
        border-radius: 12px;
    }

    [data-testid="stMain"] [data-testid="stAlert"] {
        border-radius: 15px;
    }

    [data-testid="stMain"] [data-testid="stExpander"] {
        border-color: color-mix(in srgb, currentColor 18%, transparent);
        border-radius: 14px;
        background: transparent;
    }

    @media (max-width: 1000px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1.2rem 1rem 6rem;
        }

        .hero-card {
            align-items: flex-start;
            flex-direction: column;
            gap: 1.35rem;
        }

        .hero-stat {
            width: 100%;
            flex-basis: auto;
        }

    }

    @media (max-width: 600px) {
        .welcome-flow {
            grid-template-columns: 1fr;
        }

        .welcome-step {
            padding: 0.95rem 0;
        }

        .welcome-step + .welcome-step {
            padding-left: 0;
            border-top: 1px solid color-mix(in srgb, currentColor 16%, transparent);
            border-left: 0;
        }
    }

    @media (min-width: 601px) and (max-width: 900px) {
        .welcome-flow {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }

        .welcome-step:nth-child(odd) {
            padding-left: 0;
            border-left: 0;
        }

        .welcome-step:nth-child(even) {
            padding-left: 1.1rem;
            border-left: 1px solid color-mix(in srgb, currentColor 16%, transparent);
        }

        .welcome-step:nth-child(n + 3) {
            border-top: 1px solid color-mix(in srgb, currentColor 16%, transparent);
        }
    }

    @media (max-width: 480px) {
        .hero-card {
            min-height: 0;
            gap: 1.1rem;
            padding: 1.25rem;
            border-radius: 20px;
        }

        .hero-card h1.hero-title {
            font-size: clamp(1.9rem, 8vw, 2.4rem);
        }

        .welcome-section h2.welcome-heading {
            font-size: clamp(1.35rem, 6vw, 1.55rem);
        }
    }
</style>
""", unsafe_allow_html=True)

# --- Inicialização do Estado da Sessão ---
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

st.session_state.setdefault("mensagens", [])
st.session_state.setdefault("pergunta_pendente", None)
st.session_state.setdefault("confirmacao_pendente", None)
st.session_state.setdefault("desambiguacao_pendente", None)
st.session_state.setdefault("conversa_para_apagar", None)

# --- BARRA LATERAL (Histórico e Gestão) ---
st.sidebar.markdown(
    '<div class="sidebar-brand"><div class="sidebar-mark">✳</div>'
    '<div><strong>Chatbot Local</strong><span>Seu espaço de ideias</span></div></div>',
    unsafe_allow_html=True,
)

if st.sidebar.button(
    "Nova conversa",
    key="new_conversation",
    type="primary",
    icon=":material/add_comment:",
    width="stretch",
):
    iniciar_conversa_nova()
    st.rerun()

st.sidebar.markdown("---")

try:
    res = requests.get(
        f"{API_URL}/historicos",
        timeout=HISTORY_REQUEST_TIMEOUT,
    )
    res.raise_for_status()
    historicos = res.json()
except requests.RequestException as erro:
    historicos = {}
    st.sidebar.warning(
        "Verifique `CHATBOT_API_URL` e se o serviço FastAPI está ativo.",
        title="Histórico indisponível",
        icon=":material/cloud_off:",
    )
    with st.sidebar.expander("Detalhes da conexão"):
        st.code(str(erro))

st.sidebar.markdown(
    f'<div class="sidebar-section"><span>Histórico</span>'
    f'<span class="sidebar-count">{len(historicos)}</span></div>',
    unsafe_allow_html=True,
)
consulta_historico = st.sidebar.text_input(
    "Pesquisar no histórico",
    placeholder="Buscar conversas...",
    label_visibility="collapsed",
)
conversas_filtradas = {
    sid: dados
    for sid, dados in historicos.items()
    if conversa_corresponde(dados, consulta_historico)
}

if conversas_filtradas:
    for sid, dados in conversas_filtradas.items():
        col_titulo, col_deletar = st.sidebar.columns([0.82, 0.18], gap=None)
        titulo_sessao = dados.get("titulo", "Conversa sem título")

        if col_titulo.button(
            titulo_sessao,
            key=f"select_{sid}",
            help=titulo_sessao,
            type="primary" if sid == st.session_state.session_id else "secondary",
            icon=":material/chat_bubble_outline:",
            width="stretch",
        ):
            st.session_state.session_id = sid
            st.session_state.mensagens = dados.get("mensagens", [])
            st.session_state.pergunta_pendente = dados.get("pergunta_pendente")
            st.session_state.confirmacao_pendente = dados.get("confirmacao_pendente")
            st.session_state.desambiguacao_pendente = dados.get("desambiguacao_pendente")
            st.rerun()

        if col_deletar.button(
            "✕",
            key=f"del_{sid}",
            help="Apagar conversa",
            width="stretch",
        ):
            st.session_state.conversa_para_apagar = sid
            st.rerun()
elif historicos:
    st.sidebar.info("Nenhuma conversa corresponde à pesquisa.")
else:
    st.sidebar.info("Nenhuma conversa guardada.")

if st.session_state.conversa_para_apagar:
    confirmar_exclusao_conversa(st.session_state.conversa_para_apagar)

with st.sidebar.expander("Exportar conversa atual", icon=":material/download:"):
    formato_exportacao = st.selectbox(
        "Formato",
        options=["md", "txt"],
        format_func=lambda formato: "Markdown (.md)" if formato == "md" else "Texto (.txt)",
    )
    titulo_exportacao = historicos.get(
        st.session_state.session_id, {}
    ).get("titulo", "Conversa atual")
    conteudo_exportacao = formatar_conversa(
        titulo_exportacao,
        st.session_state.mensagens,
        formato_exportacao,
    )
    st.download_button(
        f"Baixar conversa .{formato_exportacao}",
        data=conteudo_exportacao,
        file_name=f"conversa-atual.{formato_exportacao}",
        mime="text/markdown" if formato_exportacao == "md" else "text/plain",
        disabled=not st.session_state.mensagens,
        width="stretch",
    )

with st.sidebar.expander("Base de respostas e backup", icon=":material/psychology:"):
    try:
        respostas_res = requests.get(f"{API_URL}/respostas", timeout=5)
        respostas_res.raise_for_status()
        respostas_salvas = respostas_res.json()
    except requests.RequestException as e:
        respostas_salvas = []
        st.error(f"Não foi possível carregar as respostas: {e}")

    if respostas_salvas:
        ids_respostas = [item["id"] for item in respostas_salvas]
        resposta_id = st.selectbox(
            "Resposta para revisar",
            options=ids_respostas,
            format_func=lambda item_id: ", ".join(
                next(item["perguntas"] for item in respostas_salvas if item["id"] == item_id)
            )[:50],
        )
        resposta_selecionada = next(
            item for item in respostas_salvas if item["id"] == resposta_id
        )

        with st.form(f"editar_resposta_{resposta_id}"):
            perguntas_editadas = st.text_area(
                "Perguntas (uma por linha)",
                value="\n".join(resposta_selecionada["perguntas"]),
            )
            texto_resposta = st.text_area(
                "Resposta",
                value=resposta_selecionada["resposta"],
            )
            salvar_edicao = st.form_submit_button(
                "Salvar alterações",
                width="stretch",
            )

        if salvar_edicao:
            try:
                edicao_res = requests.put(
                    f"{API_URL}/respostas/{resposta_id}",
                    json={
                        "perguntas": perguntas_editadas.splitlines(),
                        "resposta": texto_resposta,
                    },
                    timeout=5,
                )
                edicao_res.raise_for_status()
                st.success("Resposta atualizada.")
                st.rerun()
            except requests.RequestException as e:
                st.error(f"Não foi possível salvar a alteração: {e}")

        confirmar_remocao = st.checkbox("Confirmar remoção desta resposta")
        if st.button(
            "Apagar resposta",
            disabled=not confirmar_remocao,
            width="stretch",
        ):
            try:
                remocao_res = requests.delete(
                    f"{API_URL}/respostas/{resposta_id}",
                    timeout=5,
                )
                remocao_res.raise_for_status()
                st.success("Resposta removida.")
                st.rerun()
            except requests.RequestException as e:
                st.error(f"Não foi possível apagar a resposta: {e}")
    else:
        st.caption("Ainda não há respostas na base local para revisar.")

    st.link_button(
        "Baixar backup dos dados",
        url=f"{API_URL}/backup",
        help="Gera e baixa um ZIP com os dados e o histórico atuais.",
        width="stretch",
    )

# Restaura uma pergunta ainda não ensinada ao reabrir o app.
conversa_atual = historicos.get(st.session_state.session_id, {})
st.session_state.pergunta_pendente = conversa_atual.get("pergunta_pendente")
st.session_state.confirmacao_pendente = conversa_atual.get("confirmacao_pendente")
st.session_state.desambiguacao_pendente = conversa_atual.get("desambiguacao_pendente")

# --- ÁREA PRINCIPAL DO CHAT ---

# Estima o tamanho do histórico da conversa ativa.
total_mensagens = len(st.session_state.mensagens)
total_caracteres = sum(len(m["content"]) for m in st.session_state.mensagens)
carga = min(1.0, max(total_caracteres / 8000, total_mensagens / 30))
carga_percentual = round(carga * 100)

faixas_cor = [
    (0.0, (46, 160, 67)),
    (0.45, (210, 153, 34)),
    (0.72, (240, 136, 62)),
    (1.0, (248, 81, 73)),
]
for indice in range(len(faixas_cor) - 1):
    inicio, cor_inicio = faixas_cor[indice]
    fim, cor_fim = faixas_cor[indice + 1]
    if carga <= fim:
        proporcao = (carga - inicio) / (fim - inicio)
        rgb = tuple(
            round(a + (b - a) * proporcao)
            for a, b in zip(cor_inicio, cor_fim)
        )
        break
else:
    rgb = faixas_cor[-1][1]
status_cor = "#{:02x}{:02x}{:02x}".format(*rgb)

if carga < 0.35:
    status_texto = "Baixa"
elif carga < 0.7:
    status_texto = "Moderada"
elif carga < 0.9:
    status_texto = "Elevada"
else:
    status_texto = "Alta"

origem_api = "LOCAL" if API_URL.startswith(("http://127.0.0.1", "http://localhost")) else "CONECTADO"
st.markdown(
    f'<section class="hero-card">'
    f'<div class="hero-copy">'
    f'<div class="hero-kicker"><span></span> SEU ASSISTENTE {origem_api}</div>'
    f'<h1 class="hero-title"><span class="hero-gradient-line">Conhecimento que</span><br>'
    f'<em class="hero-gradient-line">cresce com você.</em></h1>'
    f'<p class="hero-description">Uma conversa simples, uma memória que é sua. '
    f'Faça uma pergunta, ensine uma resposta e construa um assistente cada vez mais útil.</p>'
    f'</div>'
    f'<aside class="hero-stat" title="Indicador do tamanho do histórico desta conversa; não mede a inteligência do chatbot.">'
    f'<div class="hero-stat-label">Memória desta conversa</div>'
    f'<div class="hero-stat-number">{carga_percentual}<small>%</small></div>'
    f'<div class="hero-progress"><span style="width:{carga_percentual}%;background:{status_cor};"></span></div>'
    f'<div class="hero-stat-foot"><span>{status_texto}</span><span>{total_mensagens} mensagens</span></div>'
    f'</aside>'
    f'</section>',
    unsafe_allow_html=True,
)

if not st.session_state.mensagens:
    st.markdown(
        '<section class="welcome-section">'
        '<div class="welcome-kicker">EM TRÊS PASSOS</div>'
        '<h2 class="welcome-heading">Seu assistente aprende junto com você.</h2>'
        '<p class="welcome-description">Você pergunta, ensina e mantém o controle do que fica salvo.</p>'
        '<div class="welcome-flow">'
        '<article class="welcome-step"><span class="welcome-number">01</span><div>'
        '<h3>Faça uma pergunta</h3><p>Escreva naturalmente; ele procura a resposta na sua base.</p></div></article>'
        '<article class="welcome-step"><span class="welcome-number">02</span><div>'
        '<h3>Ensine o que falta</h3><p>Se ele não souber, ensine a resposta e ela fica salva.</p></div></article>'
        '<article class="welcome-step"><span class="welcome-number">03</span><div>'
        '<h3>Cuide da sua memória</h3><p>Revise, exporte ou faça backup quando quiser.</p></div></article>'
        '</div></section>',
        unsafe_allow_html=True,
    )

# Exibe o histórico de mensagens da sessão ativa
for msg in st.session_state.mensagens:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

if st.session_state.desambiguacao_pendente:
    pendente = st.session_state.desambiguacao_pendente
    st.info(
        f"Encontrei respostas diferentes para: **{pendente['pergunta']}**. "
        "Qual delas você quis dizer?"
    )
    candidatas = pendente.get("candidatas", [])
    if candidatas:
        with st.form(f"desambiguar_{st.session_state.session_id}"):
            indice_escolhido = st.radio(
                "Escolha a resposta mais adequada",
                options=range(len(candidatas)),
                format_func=lambda indice: (
                    f"{candidatas[indice]['pergunta_base']}: "
                    f"{candidatas[indice]['resposta'][:180]}"
                ),
            )
            escolher_resposta = st.form_submit_button(
                "Usar esta resposta",
                width="stretch",
            )

        if escolher_resposta:
            try:
                selecao_res = requests.post(
                    f"{API_URL}/desambiguar-resposta",
                    json={
                        "session_id": st.session_state.session_id,
                        "indice": indice_escolhido,
                    },
                    timeout=5,
                )
                selecao_res.raise_for_status()
                dados_selecao = selecao_res.json()
                if (
                    st.session_state.mensagens
                    and st.session_state.mensagens[-1]["role"] == "assistant"
                ):
                    st.session_state.mensagens[-1]["content"] = dados_selecao["resposta"]
                st.session_state.desambiguacao_pendente = None
                st.toast("Obrigado! Vou lembrar que essa pergunta corresponde a esta resposta.")
                st.rerun()
            except requests.RequestException as e:
                st.error(f"Não foi possível registrar sua escolha: {e}")

if st.session_state.confirmacao_pendente:
    st.info("Encontrei essa resposta por semelhança. Ela responde à sua pergunta?")
    confirmar_coluna, negar_coluna = st.columns(2)
    confirmar_match = confirmar_coluna.button(
        "👍 Sim, serve",
        key=f"confirmar_{st.session_state.session_id}",
        width="stretch",
    )
    negar_match = negar_coluna.button(
        "👎 Não, ensinar outra",
        key=f"negar_{st.session_state.session_id}",
        width="stretch",
    )

    if confirmar_match or negar_match:
        try:
            avaliacao = requests.post(
                f"{API_URL}/confirmar-resposta",
                json={
                    "session_id": st.session_state.session_id,
                    "aceita": confirmar_match,
                },
                timeout=5,
            )
            avaliacao.raise_for_status()
            dados_avaliacao = avaliacao.json()
            if (
                st.session_state.mensagens
                and st.session_state.mensagens[-1]["role"] == "assistant"
            ):
                st.session_state.mensagens[-1]["content"] = dados_avaliacao["mensagem"]
            pergunta_confirmada = st.session_state.confirmacao_pendente["pergunta"]
            st.session_state.confirmacao_pendente = None
            st.session_state.pergunta_pendente = (
                pergunta_confirmada
                if dados_avaliacao["precisa_ensino"]
                else None
            )
            st.toast(dados_avaliacao["mensagem"])
            st.rerun()
        except requests.RequestException as e:
            st.error(f"Não foi possível registrar sua avaliação: {e}")

# Permite ensinar uma resposta sem adicionar conteúdo inventado à base de conhecimento.
if st.session_state.pergunta_pendente:
    st.info(f"Ainda não sei responder: **{st.session_state.pergunta_pendente}**")
    with st.form("ensinar_resposta"):
        nova_resposta = st.text_area("Qual seria a resposta correta?")
        ensinar = st.form_submit_button("Ensinar resposta")

    if ensinar:
        try:
            resposta_ensino = requests.post(
                f"{API_URL}/ensinar",
                json={
                    "session_id": st.session_state.session_id,
                    "pergunta": st.session_state.pergunta_pendente,
                    "resposta": nova_resposta,
                },
                timeout=5,
            )
            resposta_ensino.raise_for_status()
            dados_ensino = resposta_ensino.json()
            pergunta_ensinada = st.session_state.pergunta_pendente
            for indice in range(len(st.session_state.mensagens) - 2, -1, -1):
                if (
                    st.session_state.mensagens[indice]["role"] == "user"
                    and st.session_state.mensagens[indice]["content"] == pergunta_ensinada
                    and indice + 1 < len(st.session_state.mensagens)
                    and st.session_state.mensagens[indice + 1]["role"] == "assistant"
                ):
                    st.session_state.mensagens[indice + 1]["content"] = dados_ensino["mensagem"]
                    break
            st.session_state.pergunta_pendente = None
            st.toast(dados_ensino["mensagem"])
            st.rerun()
        except requests.RequestException as e:
            st.error(f"Não foi possível salvar o que você ensinou: {e}")

# Caixa de texto para envio de mensagens
if prompt := st.chat_input(
    "Escreva sua mensagem...",
    disabled=bool(
        st.session_state.confirmacao_pendente
        or st.session_state.desambiguacao_pendente
        or st.session_state.pergunta_pendente
    ),
):
    payload = {
        "session_id": st.session_state.session_id,
        "mensagem": prompt,
    }

    try:
        with st.spinner("Pensando..."):
            response = requests.post(f"{API_URL}/chat", json=payload, timeout=15)
        response.raise_for_status()
        dados_resposta = response.json()
        resposta_bot = dados_resposta["resposta"]

        st.session_state.mensagens.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)
        with st.chat_message("assistant"):
            st.write(resposta_bot)

        st.session_state.mensagens.append({"role": "assistant", "content": resposta_bot})
        if dados_resposta["precisa_desambiguacao"]:
            st.session_state.desambiguacao_pendente = {
                "pergunta": prompt,
                "candidatas": dados_resposta["respostas_candidatas"],
            }
        elif dados_resposta["precisa_ensino"]:
            st.session_state.pergunta_pendente = prompt
        elif dados_resposta["precisa_confirmacao"]:
            st.session_state.confirmacao_pendente = {
                "pergunta": prompt,
            }
        st.rerun()
    except requests.RequestException as e:
        st.error(f"Não foi possível conectar ao servidor backend: {e}")