"""
xflow Renamer - Unit Tests
Testes para o motor de nomenclatura.
"""

import pytest
from naming_engine import (
    parse_syntax, format_number, get_letter_variant,
    should_include_format, generate_filename, generate_batch_filenames
)


class TestParseSyntax:
    """Testes para parse_syntax()."""
    
    def test_parse_default_syntax(self):
        syntax = "[LAUNCH-TAG]_[TAG-ESTEIRA]_[OBJETIVO]_[NUM][LET]_[TIPO-MÍDIA]_[POSICIONAMENTO]_[FORMATO]"
        result = parse_syntax(syntax)
        assert result == ["LAUNCH-TAG", "TAG-ESTEIRA", "OBJETIVO", "NUM", "LET", "TIPO-MÍDIA", "POSICIONAMENTO", "FORMATO"]
    
    def test_parse_empty_syntax(self):
        result = parse_syntax("")
        assert result == []
    
    def test_parse_no_placeholders(self):
        result = parse_syntax("nome_fixo")
        assert result == []


class TestFormatNumber:
    """Testes para format_number()."""
    
    def test_single_digit(self):
        assert format_number(1) == "001"
    
    def test_double_digit(self):
        assert format_number(42) == "042"
    
    def test_triple_digit(self):
        assert format_number(999) == "999"
    
    def test_zero(self):
        assert format_number(0) == "000"


class TestGetLetterVariant:
    """Testes para get_letter_variant()."""
    
    def test_first_letter(self):
        assert get_letter_variant(0) == "A"
    
    def test_second_letter(self):
        assert get_letter_variant(1) == "B"
    
    def test_last_letter(self):
        assert get_letter_variant(25) == "Z"
    
    def test_wraparound(self):
        assert get_letter_variant(26) == "A"


class TestShouldIncludeFormat:
    """Testes para should_include_format()."""
    
    def test_instagram_requires_format(self):
        assert should_include_format("IG") is True
    
    def test_facebook_requires_format(self):
        assert should_include_format("FB") is True
    
    def test_youtube_no_format(self):
        assert should_include_format("YT") is False
    
    def test_tiktok_no_format(self):
        assert should_include_format("TK") is False


class TestGenerateFilename:
    """Testes para generate_filename()."""
    
    def test_basic_generation(self):
        result = generate_filename(
            syntax="[LAUNCH-TAG]_[OBJETIVO]_[NUM][LET]",
            launch_tag="BF24",
            tag_esteira="EST01",
            objetivo="ATR",
            num=1,
            letter="A",
            tipo_midia="VID",
            posicionamento="IG",
            formato="FD",
            is_lancamento=False,
            original_extension=".mp4"
        )
        assert result == "BF24_ATR_001A.mp4"
    
    def test_lancamento_rule(self):
        """Testa regra: se for Lançamento, TAG_ESTEIRA = LAUNCH_TAG."""
        result = generate_filename(
            syntax="[LAUNCH-TAG]_[TAG-ESTEIRA]_[OBJETIVO]",
            launch_tag="XMAS24",
            tag_esteira="IGNORADO",  # Deve ser ignorado
            objetivo="CAP",
            num=1,
            letter="A",
            tipo_midia="VID",
            posicionamento="IG",
            formato="FD",
            is_lancamento=True,  # Lançamento!
            original_extension=".mp4"
        )
        assert "XMAS24_XMAS24_CAP" in result
    
    def test_number_formatting(self):
        """Testa formatação de número com 3 dígitos."""
        result = generate_filename(
            syntax="[NUM]",
            launch_tag="",
            tag_esteira="",
            objetivo="",
            num=5,
            letter="A",
            tipo_midia="VID",
            posicionamento="YT",
            formato=None,
            is_lancamento=False,
            original_extension=".mp4"
        )
        assert "005" in result
    
    def test_format_omitted_for_youtube(self):
        """Testa que FORMATO é omitido para YouTube."""
        result = generate_filename(
            syntax="[POSICIONAMENTO]_[FORMATO]",
            launch_tag="",
            tag_esteira="",
            objetivo="",
            num=1,
            letter="A",
            tipo_midia="VID",
            posicionamento="YT",
            formato="FD",  # Deve ser ignorado
            is_lancamento=False,
            original_extension=".mp4"
        )
        # Não deve conter FD, apenas YT
        assert result == "YT.mp4"
    
    def test_full_syntax(self):
        """Testa sintaxe completa."""
        result = generate_filename(
            syntax="[LAUNCH-TAG]_[TAG-ESTEIRA]_[OBJETIVO]_[NUM][LET]_[TIPO-MÍDIA]_[POSICIONAMENTO]_[FORMATO]",
            launch_tag="BF24",
            tag_esteira="EST01",
            objetivo="VENDA",
            num=3,
            letter="B",
            tipo_midia="VID",
            posicionamento="IG",
            formato="REEL",
            is_lancamento=False,
            original_extension=".mov"
        )
        assert result == "BF24_EST01_VENDA_003B_VID_IG_REEL.mov"


class TestGenerateBatchFilenames:
    """Testes para generate_batch_filenames()."""
    
    def test_batch_increment_number(self):
        """Testa incremento de número em lote."""
        files = [
            {'id': '1', 'name': 'video1.mp4'},
            {'id': '2', 'name': 'video2.mp4'},
            {'id': '3', 'name': 'video3.mp4'}
        ]
        
        result = generate_batch_filenames(
            files=files,
            syntax="[LAUNCH-TAG]_[NUM][LET]",
            launch_tag="TEST",
            tag_esteira="",
            objetivo="",
            start_num=1,
            tipo_midia="VID",
            posicionamento="IG",
            formato="FD",
            is_lancamento=False,
            letter_per_file=False,
            start_letter_index=0
        )
        
        assert len(result) == 3
        assert result[0]['new_name'] == "TEST_001A.mp4"
        assert result[1]['new_name'] == "TEST_002A.mp4"
        assert result[2]['new_name'] == "TEST_003A.mp4"
    
    def test_batch_increment_letter(self):
        """Testa incremento de letra em lote."""
        files = [
            {'id': '1', 'name': 'video1.mp4'},
            {'id': '2', 'name': 'video2.mp4'},
            {'id': '3', 'name': 'video3.mp4'}
        ]
        
        result = generate_batch_filenames(
            files=files,
            syntax="[LAUNCH-TAG]_[NUM][LET]",
            launch_tag="TEST",
            tag_esteira="",
            objetivo="",
            start_num=1,
            tipo_midia="VID",
            posicionamento="IG",
            formato="FD",
            is_lancamento=False,
            letter_per_file=True,  # Incrementa letra
            start_letter_index=0
        )
        
        assert len(result) == 3
        assert result[0]['new_name'] == "TEST_001A.mp4"
        assert result[1]['new_name'] == "TEST_001B.mp4"
        assert result[2]['new_name'] == "TEST_001C.mp4"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
