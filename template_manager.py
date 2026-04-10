"""
xflow Renamer - Template Manager
Gerencia templates de sintaxe personalizados (persistência em JSON local).
"""

import json
import os
from typing import Optional

from config import TEMPLATES_FILE, DEFAULT_SYNTAX

# Nome reservado para o template padrão
DEFAULT_TEMPLATE_NAME = "✨ Padrão"
CREATE_NEW_OPTION = "➕ Criar nova sintaxe"


def _get_templates_path() -> str:
    """Retorna o path absoluto do arquivo de templates."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, TEMPLATES_FILE)


def load_templates() -> dict[str, str]:
    """
    Carrega templates salvos do arquivo JSON.
    
    Returns:
        Dict {nome: sintaxe} com os templates salvos (sem o padrão)
    """
    path = _get_templates_path()
    if not os.path.exists(path):
        return {}
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, IOError):
        return {}


def save_template(name: str, syntax: str) -> bool:
    """
    Salva um template (cria ou sobrescreve).
    
    Args:
        name: Nome do template
        syntax: Sintaxe do template
    
    Returns:
        True se salvou com sucesso
    """
    if not name or not syntax:
        return False
    
    # Não permite sobrescrever nomes reservados
    if name in (DEFAULT_TEMPLATE_NAME, CREATE_NEW_OPTION):
        return False
    
    templates = load_templates()
    templates[name] = syntax
    
    path = _get_templates_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(templates, f, ensure_ascii=False, indent=2)
        return True
    except IOError:
        return False


def delete_template(name: str) -> bool:
    """
    Remove um template pelo nome.
    
    Args:
        name: Nome do template a remover
    
    Returns:
        True se removeu com sucesso
    """
    templates = load_templates()
    if name not in templates:
        return False
    
    del templates[name]
    
    path = _get_templates_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(templates, f, ensure_ascii=False, indent=2)
        return True
    except IOError:
        return False


def get_template_options() -> list[str]:
    """
    Retorna lista de opções para o seletor de templates.
    Inclui: Padrão + templates salvos + opção de criar novo.
    
    Returns:
        Lista de nomes de templates para o selectbox
    """
    templates = load_templates()
    options = [DEFAULT_TEMPLATE_NAME]
    options.extend(sorted(templates.keys()))
    options.append(CREATE_NEW_OPTION)
    return options


def get_syntax_for_template(name: str) -> Optional[str]:
    """
    Retorna a sintaxe de um template pelo nome.
    
    Args:
        name: Nome do template
    
    Returns:
        Sintaxe do template ou None se não encontrado
    """
    if name == DEFAULT_TEMPLATE_NAME:
        return DEFAULT_SYNTAX
    
    templates = load_templates()
    return templates.get(name)
