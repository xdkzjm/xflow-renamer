"""
XFlow Renamer - Streamlit Application & Constants
Constantes e opções para o sistema de nomenclatura de ativos.
"""

# Sintaxe padrão de nomenclatura
DEFAULT_SYNTAX = "[LAUNCH-TAG]_[TAG-ESTEIRA]_[OBJETIVO][NUM][LET]_[TIPO-MÍDIA]_[POSICIONAMENTO]_[FORMATO]"

# Tipos de campanha
CAMPAIGN_TYPES = {
    "Perpétuo": "perpetuo",
    "Lançamento": "lancamento"
}

# Opções de OBJETIVO por tipo de campanha
OBJECTIVES = {
    "perpetuo": ["ATR", "VENDA", "RMKT"],
    "lancamento": ["CAP", "ANT", "CAR"]
}

# Opções de POSICIONAMENTO
PLACEMENTS = {
    "IG": "Instagram",
    "FB": "Facebook",
    "YT": "YouTube",
    "TK": "TikTok"
}

# Posicionamentos META (requerem FORMATO)
META_PLACEMENTS = ["IG", "FB"]

# Opções de FORMATO
FORMATS = {
    "FD": "Feed",
    "ST": "Stories",
    "REEL": "Reels"
}

# Opções de TIPO-MÍDIA
MEDIA_TYPES = {
    "VID": "Vídeo",
    "IMG": "Imagem"
}

# Extensões de vídeo suportadas
VIDEO_EXTENSIONS = [".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"]

# Extensões de imagem suportadas
IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".gif", ".webp"]

# Letras para variação de criativos
LETTER_VARIANTS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

# Google Drive API Scopes
DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive"]

# Configurações de UI
UI_CONFIG = {
    "page_title": "XFlow Renamer",
    "page_icon": "🎬",
    "layout": "wide"
}

# Arquivo de templates personalizados
TEMPLATES_FILE = "templates.json"
