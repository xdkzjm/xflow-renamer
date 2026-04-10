"""
xflow Renamer - Naming Engine
Motor de nomenclatura dinâmico para geração de nomes de arquivos.
"""

import re
from typing import Optional
from config import META_PLACEMENTS, LETTER_VARIANTS


def parse_syntax(syntax: str) -> list[str]:
    """
    Extrai os placeholders da sintaxe master.
    
    Args:
        syntax: String com a sintaxe (ex: "[LAUNCH-TAG]_[OBJETIVO]")
    
    Returns:
        Lista de placeholders encontrados (ex: ["LAUNCH-TAG", "OBJETIVO"])
    """
    pattern = r'\[([^\]]+)\]'
    return re.findall(pattern, syntax)


def format_number(num: int) -> str:
    """
    Formata número com 3 dígitos.
    
    Args:
        num: Número a ser formatado
    
    Returns:
        String com 3 dígitos (ex: "001", "042", "999")
    """
    return f"{num:03d}"


def get_letter_variant(index: int) -> str:
    """
    Retorna a letra correspondente ao índice para variação de criativos.
    
    Args:
        index: Índice da variação (0 = A, 1 = B, etc.)
    
    Returns:
        Letra correspondente
    """
    if index < 0 or index >= len(LETTER_VARIANTS):
        return LETTER_VARIANTS[index % len(LETTER_VARIANTS)]
    return LETTER_VARIANTS[index]


def should_include_format(placement: str) -> bool:
    """
    Verifica se o FORMATO deve ser incluído baseado no posicionamento.
    Apenas META (IG, FB) requer formato.
    
    Args:
        placement: Código do posicionamento (IG, FB, YT, TK)
    
    Returns:
        True se formato deve ser incluído
    """
    return placement in META_PLACEMENTS


def generate_filename(
    syntax: str,
    launch_tag: str,
    tag_esteira: str,
    objetivo: str,
    num: int,
    letter: str,
    tipo_midia: str,
    posicionamento: str,
    formato: Optional[str] = None,
    is_lancamento: bool = False,
    original_extension: str = ".mp4"
) -> str:
    """
    Gera o nome do arquivo baseado na sintaxe e valores fornecidos.
    
    Args:
        syntax: Sintaxe master com placeholders
        launch_tag: Tag de lançamento/campanha
        tag_esteira: Tag da esteira (auto-preenchida se lançamento)
        objetivo: Objetivo da campanha (ATR, VENDA, CAP, etc.)
        num: Número do criativo
        letter: Letra de variação do criativo
        tipo_midia: Tipo de mídia (VID, IMG)
        posicionamento: Posicionamento (IG, FB, YT, TK)
        formato: Formato (FD, ST, REEL) - opcional para não-META
        is_lancamento: Se é campanha de lançamento
        original_extension: Extensão original do arquivo
    
    Returns:
        Nome do arquivo gerado com extensão
    """
    # Regra de negócio: Se for Lançamento, TAG_ESTEIRA = LAUNCH_TAG
    if is_lancamento:
        tag_esteira = launch_tag
    
    # Formata número com 3 dígitos
    num_formatted = format_number(num)
    
    # Monta dicionário de substituições
    replacements = {
        "LAUNCH-TAG": launch_tag.upper(),
        "TAG-ESTEIRA": tag_esteira.upper(),
        "OBJETIVO": objetivo.upper(),
        "NUM": num_formatted,
        "LET": letter.upper(),
        "TIPO-MÍDIA": tipo_midia.upper(),
        "POSICIONAMENTO": posicionamento.upper(),
    }
    
    # Adiciona FORMATO apenas se aplicável
    if should_include_format(posicionamento) and formato:
        replacements["FORMATO"] = formato.upper()
    else:
        replacements["FORMATO"] = ""
    
    # Gera o nome substituindo placeholders
    result = syntax
    for placeholder, value in replacements.items():
        result = result.replace(f"[{placeholder}]", value)
    
    # Remove underscores duplicados ou finais (caso FORMATO seja vazio)
    result = re.sub(r'_+', '_', result)
    result = result.strip('_')
    
    # Adiciona extensão
    if not result.endswith(original_extension):
        result += original_extension
    
    return result

def extract_variant_base(filename: str) -> str:
    """
    Extrai a variante base do criativo, despida de resolução e formato.
    Mantém indicadores de versão/letra (ex: 01A, -v2).
    """
    name = re.sub(r'\.[^.]+$', '', filename)
    name = re.sub(r'[-_]?\d{3,4}\s*x\s*\d{3,4}', '', name, flags=re.IGNORECASE)
    name = re.sub(r'[-_]?\b\d{1,2}x\d{1,2}\b', '', name, flags=re.IGNORECASE)
    
    # Remove sufixos comuns que o app adiciona (FD, ST, IG, FB, IMG, VID)
    # Roda até 3 vezes para limpar sufixos compostos (_IMG_IG_FD)
    for _ in range(3):
        name = re.sub(r'[-_](FD|ST|REEL|IMG|VID|IG|FB|TK|YT)$', '', name, flags=re.IGNORECASE)
        
    name = re.sub(r'[-_]+', '-', name)
    return name.strip('-_ ')


def extract_group_base(variant_name: str) -> str:
    """
    Extrai o grupo base a partir da variante (reunião dos mesmos criativos).
    Remove letras finais (A, B) ou versões (v1, v2).
    """
    # Remove letras A-Z se estiverem grudadas num dígito no final (ex: VENDA001A -> VENDA001)
    group = re.sub(r'(\d)[A-Z]$', r'\1', variant_name, flags=re.IGNORECASE)
    # Remove sufixos de versão (ex: criativo-01-v2 -> criativo-01)
    group = re.sub(r'[-_]v\d+$', '', group, flags=re.IGNORECASE)
    
    group = re.sub(r'[-_]+', '-', group)
    return group.strip('-_ ')


def generate_batch_filenames(
    files: list[dict],
    syntax: str,
    launch_tag: str,
    tag_esteira: str,
    objetivo: str,
    start_num: int,
    tipo_midia: str,
    posicionamento: str,
    formato: Optional[str],
    is_lancamento: bool,
    letter_per_file: bool = False,
    start_letter_index: int = 0
) -> list[dict]:
    """
    Gera nomes para uma lista de arquivos com agrupamento automático.
    
    - Imagem/copy IDÊNTICAS, só muda formato (ex: 4x5 e 9x16): recebe mesma LETRA e NÚMERO.
    - Se tem marcação de versão no arquivo original (1A, 1B): mesma NÚMERO, letras alternam.
    - Se é um criativo totalmente diferente: incrementa o NÚMERO.
    """
    from collections import OrderedDict
    
    # ── Fase 1: Agrupar arquivos por grupo criativo ──
    groups = OrderedDict()  # group_base -> [file, file, ...]
    for file in files:
        var_base = extract_variant_base(file['name'])
        group_base = extract_group_base(var_base)
        
        # O arquivo precisa guardar a variante para sabermos se é só formato diferente
        file['_variant_base'] = var_base
        
        if group_base not in groups:
            groups[group_base] = []
        groups[group_base].append(file)
    
    # ── Fase 2: Gerar nomes ──
    results = []
    current_num = start_num
    
    for group_base, group_files in groups.items():
        # Identifica todas as variantes ÚNICAS dentro deste grupo
        unique_variants = []
        for f in group_files:
            if f['_variant_base'] not in unique_variants:
                unique_variants.append(f['_variant_base'])
        
        # Mapeia cada variante única para uma letra sequencial
        letter_map = {}
        for idx, var in enumerate(unique_variants):
            letter_map[var] = get_letter_variant(start_letter_index + idx)
            
        for file in group_files:
            original_name = file['name']
            
            ext_match = re.search(r'\.[^.]+$', original_name)
            extension = ext_match.group() if ext_match else ".mp4"
            
            detected = file.get('detected_format', '—')
            file_formato = detected if detected != '—' else formato
            
            # Pega a letra mapeada para esta variante específica
            assigned_letter = letter_map[file['_variant_base']]
            
            new_name = generate_filename(
                syntax=syntax,
                launch_tag=launch_tag,
                tag_esteira=tag_esteira,
                objetivo=objetivo,
                num=current_num,
                letter=assigned_letter,
                tipo_midia=tipo_midia,
                posicionamento=posicionamento,
                formato=file_formato,
                is_lancamento=is_lancamento,
                original_extension=extension
            )
            
            results.append({
                'id': file['id'],
                'original_name': original_name,
                'new_name': new_name,
                'detected_format': detected,
                'creative_group': group_base
            })
            
        current_num += 1
    
    return results

