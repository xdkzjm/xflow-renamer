"""
xflow Renamer - Streamlit Application
Interface principal para renomeação automatizada de ativos de vídeo.
"""

import streamlit as st
import pandas as pd
from typing import Optional
from PIL import Image

from config import (
    UI_CONFIG, DEFAULT_SYNTAX, CAMPAIGN_TYPES, OBJECTIVES,
    PLACEMENTS, FORMATS, MEDIA_TYPES, LETTER_VARIANTS, META_PLACEMENTS
)
from naming_engine import generate_batch_filenames, parse_syntax, should_include_format
from drive_service import DriveService
from template_manager import (
    load_templates, save_template, delete_template,
    get_template_options, get_syntax_for_template,
    DEFAULT_TEMPLATE_NAME, CREATE_NEW_OPTION
)


# ─── Page Config ──────────────────────────────────────────────────────────────
_favicon = Image.open("favicon.png")
st.set_page_config(
    page_title=UI_CONFIG["page_title"],
    page_icon=_favicon,
    layout=UI_CONFIG["layout"]
)

# ─── Minimalist Dark CSS ─────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* ── Root Variables ────────────────────────── */
    :root {
        --bg-primary: #1a1d23;
        --bg-card: #22262e;
        --bg-card-hover: #2a2e37;
        --border: #333842;
        --border-subtle: #3e4451;
        --text-primary: #f0f6fc;
        --text-secondary: #9ca3af;
        --text-muted: #6b7280;
        --accent: #8b5cf6;
        --accent-subtle: rgba(139, 92, 246, 0.12);
        --accent-border: rgba(139, 92, 246, 0.3);
        --green: #3fb950;
        --green-subtle: rgba(63, 185, 80, 0.1);
        --yellow: #d29922;
        --yellow-subtle: rgba(210, 153, 34, 0.1);
        --red: #f85149;
    }

    /* ── Global ────────────────────────────────── */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: var(--bg-primary) !important;
    }

    /* ── Header ────────────────────────────────── */
    .app-header {
        padding: 2rem 0 1.5rem;
        border-bottom: 1px solid var(--border);
        margin-bottom: 2rem;
    }
    .app-header h1 {
        color: var(--text-primary);
        font-size: 1.5rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.3px;
    }
    .app-header h1 .accent { color: var(--accent); }
    .app-header .subtitle {
        color: var(--text-secondary);
        font-size: 0.85rem;
        font-weight: 400;
        margin-top: 0.25rem;
    }

    /* ── Cards ─────────────────────────────────── */
    .card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 1.5rem;
        margin-bottom: 1rem;
    }
    .card-header {
        color: var(--text-primary);
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin: 0 0 1.25rem;
        padding-bottom: 0.75rem;
        border-bottom: 1px solid var(--border);
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .card-header .dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        display: inline-block;
    }
    .card-header .dot-violet { background: var(--accent); }
    .card-header .dot-green { background: var(--green); }
    .card-header .dot-blue { background: #58a6ff; }
    .card-header .dot-amber { background: var(--yellow); }
    .card-header .dot-rose { background: #f85149; }

    /* ── Section Labels ────────────────────────── */
    .section-label {
        color: var(--text-secondary);
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 0.75rem;
    }

    /* ── Welcome / Connect Card ────────────────── */
    .connect-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 3rem 2rem;
        text-align: center;
    }
    .connect-card h3 {
        color: var(--text-primary);
        font-size: 1.1rem;
        font-weight: 600;
        margin: 0 0 0.5rem;
    }
    .connect-card p {
        color: var(--text-secondary);
        font-size: 0.85rem;
        margin: 0;
        line-height: 1.6;
    }

    /* ── Naming Example ────────────────────────── */
    .naming-example {
        background: var(--green-subtle);
        border: 1px solid rgba(63, 185, 80, 0.2);
        border-radius: 6px;
        padding: 0.75rem 1rem;
        margin-top: 0.75rem;
    }
    .naming-example .label {
        color: var(--text-muted);
        font-size: 0.65rem;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        font-weight: 600;
        margin-bottom: 0.25rem;
    }
    .naming-example .value {
        color: var(--green);
        font-size: 0.95rem;
        font-weight: 600;
        font-family: 'SF Mono', 'Fira Code', 'Cascadia Code', monospace;
        letter-spacing: 0.3px;
        word-break: break-all;
    }

    /* ── Folder Badge ──────────────────────────── */
    .folder-badge {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 6px;
        padding: 0.5rem 0.75rem;
        color: var(--text-secondary);
        font-size: 0.8rem;
        font-weight: 500;
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
    }
    .folder-badge strong { color: var(--text-primary); }

    /* ── Sidebar ───────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: var(--bg-card) !important;
        border-right: 1px solid var(--border) !important;
    }
    section[data-testid="stSidebar"] .stMarkdown h2 {
        font-size: 0.7rem !important;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        color: var(--text-muted) !important;
        font-weight: 600;
        margin-top: 1.5rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid var(--border);
    }

    /* ── Status Badges ─────────────────────────── */
    .status-connected {
        background: var(--green-subtle);
        border: 1px solid rgba(63, 185, 80, 0.25);
        border-radius: 6px;
        padding: 0.5rem 0.75rem;
        color: var(--green);
        font-weight: 500;
        font-size: 0.8rem;
        display: flex;
        align-items: center;
        gap: 0.4rem;
    }
    .status-disconnected {
        background: var(--yellow-subtle);
        border: 1px solid rgba(210, 153, 34, 0.25);
        border-radius: 6px;
        padding: 0.5rem 0.75rem;
        color: var(--yellow);
        font-weight: 500;
        font-size: 0.8rem;
        display: flex;
        align-items: center;
        gap: 0.4rem;
    }

    /* ── Buttons ────────────────────────────────── */
    .stButton > button[kind="primary"] {
        background: var(--accent) !important;
        border: none !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.8rem !important;
        padding: 0.5rem 1.25rem !important;
        transition: all 0.15s ease !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #7c3aed !important;
        transform: translateY(-1px) !important;
    }
    .stButton > button[kind="secondary"] {
        background: transparent !important;
        border: 1px solid var(--border) !important;
        border-radius: 6px !important;
        color: var(--text-secondary) !important;
        font-weight: 500 !important;
        font-size: 0.8rem !important;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: var(--border-subtle) !important;
        color: var(--text-primary) !important;
    }

    /* ── Inputs ─────────────────────────────────── */
    .stTextInput > div > div > input,
    .stSelectbox > div > div,
    .stNumberInput > div > div > input,
    .stTextArea > div > div > textarea {
        border-radius: 6px !important;
        border-color: var(--border-subtle) !important;
        background: rgba(0, 0, 0, 0.2) !important;
        color: var(--text-primary) !important;
        font-size: 0.85rem !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--accent-border) !important;
        box-shadow: 0 0 0 2px var(--accent-subtle) !important;
    }

    /* ── Labels ─────────────────────────────────── */
    .stTextInput label, .stSelectbox label,
    .stNumberInput label, .stTextArea label,
    .stRadio label {
        color: var(--text-secondary) !important;
        font-size: 0.78rem !important;
        font-weight: 500 !important;
    }

    /* ── Radio ──────────────────────────────────── */
    .stRadio > div {
        gap: 0.5rem !important;
    }

    /* ── Markdown headings inside columns ──────── */
    .stMarkdown h5 {
        color: var(--text-primary) !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.5px !important;
        margin-bottom: 0.6rem !important;
    }

    /* ── Dataframe ─────────────────────────────── */
    .stDataFrame { border-radius: 8px; overflow: hidden; }
    .stDataFrame [data-testid="stDataFrameResizable"] {
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
    }

    /* ── Dividers ──────────────────────────────── */
    hr {
        border-color: var(--border) !important;
        margin: 1.5rem 0 !important;
    }

    /* ── Variation Explainer ────────────────────── */
    .var-explainer {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 6px;
        padding: 0.75rem 1rem;
        margin-top: 0.5rem;
    }
    .var-explainer .title {
        color: var(--text-muted);
        font-size: 0.65rem;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        font-weight: 600;
        margin-bottom: 0.4rem;
    }
    .var-row {
        display: flex;
        gap: 0.4rem;
        flex-wrap: wrap;
        margin-bottom: 0.25rem;
    }
    .var-tag {
        background: var(--accent-subtle);
        border: 1px solid var(--accent-border);
        border-radius: 4px;
        padding: 0.15rem 0.5rem;
        font-family: 'SF Mono', 'Fira Code', monospace;
        font-size: 0.75rem;
        color: #c4b5fd;
    }
    .var-tag-alt {
        background: var(--yellow-subtle);
        border: 1px solid rgba(210, 153, 34, 0.25);
        border-radius: 4px;
        padding: 0.15rem 0.5rem;
        font-family: 'SF Mono', 'Fira Code', monospace;
        font-size: 0.75rem;
        color: var(--yellow);
    }

    /* ── Tag Pills (sidebar) ───────────────────── */
    .tag-pill {
        display: inline-block;
        background: var(--accent-subtle);
        border: 1px solid var(--accent-border);
        border-radius: 4px;
        padding: 0.12rem 0.45rem;
        font-family: 'SF Mono', 'Fira Code', monospace;
        font-size: 0.7rem;
        color: #c4b5fd;
        margin: 0.1rem;
    }

    /* ── Streamlit overrides for clean look ────── */
    .stCaption { color: var(--text-muted) !important; font-size: 0.75rem !important; }
    [data-testid="stMetricValue"] { color: var(--text-primary) !important; }

    /* ── Remove Streamlit branding ──────────────── */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header[data-testid="stHeader"] { background: transparent !important; }

    /* ── Code blocks in sidebar ─────────────────── */
    .stCodeBlock {
        border: 1px solid var(--border) !important;
        border-radius: 6px !important;
    }
</style>
""", unsafe_allow_html=True)


# ─── Session State ────────────────────────────────────────────────────────────
def init_session_state():
    """Inicializa variáveis de sessão."""
    if 'drive_service' not in st.session_state:
        st.session_state.drive_service = DriveService()
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
        # Auto-connect no cloud (secrets disponíveis)
        try:
            if st.secrets.get("google_oauth", None):
                st.session_state.drive_service.authenticate()
                st.session_state.authenticated = True
        except Exception:
            pass
    if 'files' not in st.session_state:
        st.session_state.files = []
    if 'preview_data' not in st.session_state:
        st.session_state.preview_data = []
    if 'folder_name' not in st.session_state:
        st.session_state.folder_name = ""


# ─── Header ───────────────────────────────────────────────────────────────────
def render_header():
    st.markdown("""
    <div class="app-header">
        <h1>XFlow <span class="accent">Renamer</span></h1>
        <div class="subtitle">Renomeação automatizada de ativos de mídia</div>
    </div>
    """, unsafe_allow_html=True)


# ─── Sidebar: Auth ────────────────────────────────────────────────────────────
def render_auth_section():
    st.sidebar.markdown("## Conexão")

    if st.session_state.authenticated:
        st.sidebar.markdown("""
        <div class="status-connected">
            <span>●</span> Google Drive conectado
        </div>
        """, unsafe_allow_html=True)
        if st.sidebar.button("Reconectar", use_container_width=True):
            try:
                st.session_state.drive_service.authenticate()
                st.sidebar.success("Reconectado!")
            except Exception as e:
                st.sidebar.error(f"Erro: {e}")
    else:
        st.sidebar.markdown("""
        <div class="status-disconnected">
            <span>●</span> Não conectado
        </div>
        """, unsafe_allow_html=True)
        if st.sidebar.button("Conectar Google Drive", type="primary", use_container_width=True):
            try:
                st.session_state.drive_service.authenticate()
                st.session_state.authenticated = True
                st.rerun()
            except FileNotFoundError as e:
                st.sidebar.error(str(e))
            except Exception as e:
                st.sidebar.error(f"Erro: {e}")


# ─── Sidebar: Templates ──────────────────────────────────────────────────────
def render_syntax_editor():
    """Renderiza editor de sintaxe com seletor de templates."""
    st.sidebar.markdown("## Template")

    options = get_template_options()
    selected = st.sidebar.selectbox(
        "Selecionar template",
        options=options,
        index=0,
        label_visibility="collapsed"
    )

    syntax = DEFAULT_SYNTAX

    if selected == DEFAULT_TEMPLATE_NAME:
        st.sidebar.code(DEFAULT_SYNTAX, language=None)
        syntax = DEFAULT_SYNTAX

    elif selected == CREATE_NEW_OPTION:
        syntax = st.sidebar.text_area(
            "Nova sintaxe",
            value="",
            height=80,
            placeholder="[LAUNCH-TAG]_[OBJETIVO][NUM][LET]",
            help="Use [PLACEHOLDER] para definir campos dinâmicos"
        )

        template_name = st.sidebar.text_input(
            "Nome do template",
            placeholder="Ex: YouTube Simples"
        )

        if st.sidebar.button("Salvar Template", type="primary",
                             use_container_width=True,
                             disabled=not (syntax and template_name)):
            if save_template(template_name, syntax):
                st.sidebar.success(f"'{template_name}' salvo!")
                st.rerun()
            else:
                st.sidebar.error("Erro ao salvar.")

    else:
        saved_syntax = get_syntax_for_template(selected)
        if saved_syntax:
            syntax = saved_syntax
            st.sidebar.code(syntax, language=None)

            if st.sidebar.button("Excluir Template", use_container_width=True):
                if delete_template(selected):
                    st.sidebar.success(f"'{selected}' excluído.")
                    st.rerun()
                else:
                    st.sidebar.error("Erro ao excluir.")
        else:
            st.sidebar.error("Template não encontrado.")
            syntax = DEFAULT_SYNTAX

    # Tags detectadas
    placeholders = parse_syntax(syntax)
    if placeholders:
        tags_html = " ".join(f'<span class="tag-pill">{p}</span>' for p in placeholders)
        st.sidebar.markdown(f"""
        <div style="margin-top:0.75rem;">
            <div style="color:var(--text-muted);font-size:0.65rem;
                        text-transform:uppercase;letter-spacing:1px;
                        font-weight:600;margin-bottom:0.4rem;">Tags detectadas</div>
            <div style="display:flex;flex-wrap:wrap;gap:0.2rem;">{tags_html}</div>
        </div>
        """, unsafe_allow_html=True)

    return syntax


# ─── Helper: Select or Custom ─────────────────────────────────────────────────
CUSTOM_OPTION = "✏️ Personalizado"


def select_or_custom(label, options, format_func=None, help_text=None, placeholder="Digite o valor"):
    """Selectbox com opção de valor personalizado no final."""
    all_options = list(options) + [CUSTOM_OPTION]

    kwargs = {"label": label, "options": all_options, "help": help_text}

    if format_func:
        def fmt(x):
            return x if x == CUSTOM_OPTION else format_func(x)
        kwargs["format_func"] = fmt

    selected = st.selectbox(**kwargs)

    if selected == CUSTOM_OPTION:
        custom_val = st.text_input(
            f"{label} (personalizado)",
            placeholder=placeholder,
            help="Digite seu valor customizado em MAIÚSCULAS"
        )
        return custom_val.upper().strip() if custom_val else ""
    return selected


# ─── Naming Config ────────────────────────────────────────────────────────────
def render_naming_inputs(syntax: str) -> dict:
    """Renderiza inputs para preenchimento das tags."""

    st.markdown("""
    <div class="card-header">
        <span class="dot dot-violet"></span>
        Configuração de Nomenclatura
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("##### Campanha")

        campaign_type = st.selectbox(
            "Tipo de Campanha",
            options=list(CAMPAIGN_TYPES.keys()),
        )
        is_lancamento = CAMPAIGN_TYPES[campaign_type] == "lancamento"

        launch_tag = st.text_input(
            "LAUNCH-TAG",
            placeholder="Ex: BF24, XMAS24",
            help="Identificador único da campanha"
        )

        tag_esteira = st.text_input(
            "TAG-ESTEIRA",
            value=launch_tag if is_lancamento else "",
            disabled=is_lancamento,
            placeholder="Ex: ESTEIRA01",
            help="Auto-preenchida em Lançamentos"
        )
        if is_lancamento:
            tag_esteira = launch_tag

    with col2:
        st.markdown("##### Criativos")

        objetivos = OBJECTIVES.get(CAMPAIGN_TYPES[campaign_type], [])
        objetivo = select_or_custom(
            "OBJETIVO",
            options=objetivos,
            placeholder="Ex: CONV, EDU, TRAF"
        )

        tipo_midia = select_or_custom(
            "TIPO-MÍDIA",
            options=list(MEDIA_TYPES.keys()),
            format_func=lambda x: f"{x} — {MEDIA_TYPES[x]}",
            placeholder="Ex: POD, ANI"
        )

        st.markdown("##### Numeração")
        start_num = st.number_input(
            "Número inicial",
            min_value=1,
            max_value=999,
            value=1,
            help="Início do contador (3 dígitos)"
        )

    with col3:
        st.markdown("##### Plataforma")

        posicionamento = select_or_custom(
            "POSICIONAMENTO",
            options=list(PLACEMENTS.keys()),
            format_func=lambda x: f"{x} — {PLACEMENTS[x]}",
            placeholder="Ex: LI, TW, PN"
        )

        formato = None
        if should_include_format(posicionamento):
            if st.session_state.files:
                st.caption("Formato auto-detectado por arquivo")
                formato = select_or_custom(
                    "FORMATO (fallback)",
                    options=list(FORMATS.keys()),
                    format_func=lambda x: f"{x} — {FORMATS[x]}",
                    help_text="Usado apenas se a detecção automática falhar",
                    placeholder="Ex: BN, SQ"
                )
            else:
                formato = select_or_custom(
                    "FORMATO",
                    options=list(FORMATS.keys()),
                    format_func=lambda x: f"{x} — {FORMATS[x]}",
                    placeholder="Ex: BN, SQ"
                )
        else:
            st.caption("Formato não se aplica a YouTube/TikTok")

        st.markdown("##### Variação")
        letter_mode = st.radio(
            "Modo de incremento",
            options=["Número", "Letra"],
            horizontal=True,
            help="**Número**: 001A → 002A → 003A\n\n**Letra**: 001A → 001B → 001C"
        )

        start_letter = st.selectbox(
            "Letra inicial",
            options=LETTER_VARIANTS[:10],
            index=0
        )

    # ── Explainer Box ──────────────────────────
    if objetivo and launch_tag:
        if letter_mode == "Número":
            examples = [
                f"{objetivo}{str(start_num+i).zfill(3)}{start_letter}"
                for i in range(3)
            ]
        else:
            letter_idx = LETTER_VARIANTS.index(start_letter)
            examples = [
                f"{objetivo}{str(start_num).zfill(3)}{LETTER_VARIANTS[letter_idx+i]}"
                for i in range(3) if letter_idx+i < len(LETTER_VARIANTS)
            ]

        tags_html = " ".join(f'<span class="var-tag">{e}</span>' for e in examples)
        alt_example = f"{objetivo}{str(start_num).zfill(3)}{'B' if start_letter == 'A' else 'A'}"

        st.markdown(f"""
        <div class="var-explainer">
            <div class="title">Sequência de variações</div>
            <div class="var-row">{tags_html}<span style="color:var(--text-muted);font-size:0.75rem;">…</span></div>
            <div style="color:var(--text-muted);font-size:0.72rem;margin-top:0.35rem;">
                Mesmo criativo, variação diferente → <span class="var-tag-alt">{alt_example}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    return {
        'campaign_type': campaign_type,
        'is_lancamento': is_lancamento,
        'launch_tag': launch_tag,
        'tag_esteira': tag_esteira,
        'objetivo': objetivo,
        'tipo_midia': tipo_midia,
        'posicionamento': posicionamento,
        'formato': formato,
        'start_num': start_num,
        'letter_mode': letter_mode,
        'start_letter': start_letter,
        'start_letter_index': LETTER_VARIANTS.index(start_letter)
    }


# ─── Folder Input ─────────────────────────────────────────────────────────────
def render_folder_input() -> Optional[str]:
    st.markdown("""
    <div class="card-header">
        <span class="dot dot-blue"></span>
        Pasta do Google Drive
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([4, 1])

    with col1:
        folder_url = st.text_input(
            "Link da pasta",
            placeholder="https://drive.google.com/drive/folders/...",
            label_visibility="collapsed"
        )

    with col2:
        list_button = st.button("Buscar", type="primary",
                                use_container_width=True,
                                disabled=not folder_url)

    if list_button and folder_url:
        return folder_url

    return None


# ─── List Files ───────────────────────────────────────────────────────────────
def list_files_from_folder(folder_url: str):
    if not st.session_state.authenticated:
        st.error("Conecte-se ao Google Drive primeiro.")
        return

    drive = st.session_state.drive_service
    folder_id = drive.extract_folder_id(folder_url)

    if not folder_id:
        st.error("Não foi possível extrair o ID da pasta.")
        return

    with st.spinner("Buscando arquivos…"):
        try:
            folder_info = drive.get_folder_info(folder_id)
            if folder_info:
                st.session_state.folder_name = folder_info.get('name', 'Pasta')

            files = drive.list_video_files(folder_id)
            st.session_state.files = files

            if files:
                st.success(f"{len(files)} arquivos encontrados")
            else:
                st.warning("Nenhum arquivo de mídia encontrado.")

        except Exception as e:
            st.error(f"Erro: {e}")


# ─── Preview Table ────────────────────────────────────────────────────────────
def render_preview_table(syntax: str, naming_config: dict):
    if not st.session_state.files:
        return

    st.markdown("""
    <div class="card-header">
        <span class="dot dot-green"></span>
        Preview de Renomeação
    </div>
    """, unsafe_allow_html=True)

    if not naming_config['launch_tag']:
        st.warning("Preencha LAUNCH-TAG para gerar preview.")
        return

    preview_data = generate_batch_filenames(
        files=st.session_state.files,
        syntax=syntax,
        launch_tag=naming_config['launch_tag'],
        tag_esteira=naming_config['tag_esteira'],
        objetivo=naming_config['objetivo'],
        start_num=naming_config['start_num'],
        tipo_midia=naming_config['tipo_midia'],
        posicionamento=naming_config['posicionamento'],
        formato=naming_config['formato'],
        is_lancamento=naming_config['is_lancamento'],
        letter_per_file=(naming_config['letter_mode'] == "Letra"),
        start_letter_index=naming_config['start_letter_index']
    )

    st.session_state.preview_data = preview_data

    # Inclui formato detectado e grupo na tabela
    show_format = should_include_format(naming_config['posicionamento'])
    rows = []
    for item in preview_data:
        detected = item.get('detected_format', '—')
        fmt_label = {'FD': 'Feed', 'ST': 'Stories', 'REEL': 'Reels'}.get(detected, detected)
        row = {
            "Nome Atual": item['original_name'],
            "Novo Nome": item['new_name'],
            "Grupo": item.get('creative_group', '—'),
        }
        if show_format:
            row["Formato"] = f"{detected} ({fmt_label})" if detected != '—' else '— (fallback)'
        rows.append(row)
    df = pd.DataFrame(rows)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
    )

    if preview_data:
        st.markdown(f"""
        <div class="naming-example">
            <div class="label">Exemplo gerado</div>
            <div class="value">{preview_data[0]['new_name']}</div>
        </div>
        """, unsafe_allow_html=True)


# ─── Execution ────────────────────────────────────────────────────────────────
def render_execution_section():
    if not st.session_state.preview_data:
        return

    st.markdown("""
    <div class="card-header">
        <span class="dot dot-rose"></span>
        Executar Renomeação
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 3])

    with col1:
        execute_button = st.button(
            "Renomear Arquivos",
            type="primary",
            use_container_width=True
        )

    with col2:
        st.caption("Esta ação modificará os nomes dos arquivos no Google Drive. Confira o preview acima.")

    if execute_button:
        execute_batch_rename()


def execute_batch_rename():
    if not st.session_state.authenticated:
        st.error("Conecte-se ao Google Drive!")
        return

    drive = st.session_state.drive_service
    preview_data = st.session_state.preview_data

    progress_bar = st.progress(0)
    status_text = st.empty()

    def update_progress(current, total):
        progress_bar.progress(current / total)
        status_text.text(f"Renomeando {current}/{total}…")

    try:
        results = drive.batch_rename(preview_data, progress_callback=update_progress)

        progress_bar.progress(1.0)

        success_count = len(results['success'])
        failed_count = len(results['failed'])

        if success_count > 0:
            st.success(f"{success_count} arquivos renomeados!")

        if failed_count > 0:
            st.error(f"{failed_count} falhas:")
            for name, error in zip(results['failed'], results['errors']):
                st.text(f"  • {name}: {error}")

        st.session_state.preview_data = []
        st.session_state.files = []

    except Exception as e:
        st.error(f"Erro: {e}")


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    init_session_state()

    # Header
    render_header()

    # Sidebar
    render_auth_section()
    syntax = render_syntax_editor()

    # ── Naming config is ALWAYS visible ──────────────────
    naming_config = render_naming_inputs(syntax)

    st.divider()

    # ── Drive operations require auth ────────────────────
    if not st.session_state.authenticated:
        st.markdown("""
        <div class="connect-card">
            <h3>Conecte o Google Drive para continuar</h3>
            <p>A configuração acima já está pronta. Autentique na barra lateral para colar o link da pasta e renomear.</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Folder
        folder_url = render_folder_input()
        if folder_url:
            list_files_from_folder(folder_url)

    # If files loaded
    if st.session_state.files:
        st.divider()

        if st.session_state.folder_name:
            st.markdown(f"""
            <div class="folder-badge">
                📂 <strong>{st.session_state.folder_name}</strong>
                <span style="opacity:0.3">·</span>
                {len(st.session_state.files)} arquivos
            </div>
            """, unsafe_allow_html=True)
            st.write("")

        # ── Format detection table ──────────────────
        has_formats = any(f.get('detected_format', '—') != '—' for f in st.session_state.files)
        if has_formats:
            st.markdown("""
            <div class="card-header">
                <span class="dot dot-amber"></span>
                Formato Detectado
            </div>
            """, unsafe_allow_html=True)

            format_data = []
            for f in st.session_state.files:
                meta = f.get('videoMediaMetadata', {})
                w = meta.get('width', '?')
                h = meta.get('height', '?')
                detected = f.get('detected_format', '—')
                format_data.append({
                    "Arquivo": f['name'],
                    "Resolução": f"{w}×{h}" if w != '?' else "—",
                    "Formato": detected
                })

            df_fmt = pd.DataFrame(format_data)
            st.dataframe(df_fmt, use_container_width=True, hide_index=True)

            st.divider()

        render_preview_table(syntax, naming_config)

        st.divider()

        render_execution_section()


if __name__ == "__main__":
    main()
