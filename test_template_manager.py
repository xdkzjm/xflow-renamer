"""
xflow Renamer - Template Manager Tests
Testes para persistência de templates de sintaxe.
"""

import os
import json
import pytest
import tempfile
from unittest.mock import patch

from template_manager import (
    load_templates, save_template, delete_template,
    get_template_options, get_syntax_for_template,
    DEFAULT_TEMPLATE_NAME, CREATE_NEW_OPTION
)
from config import DEFAULT_SYNTAX


@pytest.fixture
def temp_templates_file(tmp_path):
    """Fixture que redireciona templates para um arquivo temporário."""
    temp_file = str(tmp_path / "templates.json")
    with patch("template_manager._get_templates_path", return_value=temp_file):
        yield temp_file


class TestLoadTemplates:
    """Testes para load_templates()."""

    def test_load_empty_file(self, temp_templates_file):
        """Retorna dict vazio quando arquivo não existe."""
        result = load_templates()
        assert result == {}

    def test_load_existing_templates(self, temp_templates_file):
        """Carrega templates existentes do JSON."""
        data = {"Meu Template": "[LAUNCH-TAG]_[NUM]"}
        with open(temp_templates_file, "w") as f:
            json.dump(data, f)
        
        result = load_templates()
        assert result == data

    def test_load_corrupted_file(self, temp_templates_file):
        """Retorna dict vazio para arquivo corrompido."""
        with open(temp_templates_file, "w") as f:
            f.write("not valid json {{{")
        
        result = load_templates()
        assert result == {}


class TestSaveTemplate:
    """Testes para save_template()."""

    def test_save_new_template(self, temp_templates_file):
        """Salva um novo template com sucesso."""
        result = save_template("YouTube", "[LAUNCH-TAG]_[NUM][LET]")
        assert result is True
        
        templates = load_templates()
        assert "YouTube" in templates
        assert templates["YouTube"] == "[LAUNCH-TAG]_[NUM][LET]"

    def test_overwrite_existing(self, temp_templates_file):
        """Sobrescreve template com mesmo nome."""
        save_template("T1", "[OLD]")
        save_template("T1", "[NEW]")
        
        templates = load_templates()
        assert templates["T1"] == "[NEW]"

    def test_save_empty_name_fails(self, temp_templates_file):
        """Falha ao salvar com nome vazio."""
        assert save_template("", "[NUM]") is False

    def test_save_empty_syntax_fails(self, temp_templates_file):
        """Falha ao salvar com sintaxe vazia."""
        assert save_template("Test", "") is False

    def test_save_reserved_name_fails(self, temp_templates_file):
        """Não permite salvar com nome reservado."""
        assert save_template(DEFAULT_TEMPLATE_NAME, "[NUM]") is False
        assert save_template(CREATE_NEW_OPTION, "[NUM]") is False

    def test_save_multiple_templates(self, temp_templates_file):
        """Salva múltiplos templates mantendo todos."""
        save_template("A", "[A]")
        save_template("B", "[B]")
        save_template("C", "[C]")
        
        templates = load_templates()
        assert len(templates) == 3


class TestDeleteTemplate:
    """Testes para delete_template()."""

    def test_delete_existing(self, temp_templates_file):
        """Deleta template existente."""
        save_template("ToDelete", "[X]")
        result = delete_template("ToDelete")
        
        assert result is True
        assert "ToDelete" not in load_templates()

    def test_delete_nonexistent(self, temp_templates_file):
        """Falha ao deletar template inexistente."""
        result = delete_template("Nope")
        assert result is False

    def test_delete_keeps_others(self, temp_templates_file):
        """Deletar um template mantém os outros."""
        save_template("Keep", "[K]")
        save_template("Remove", "[R]")
        delete_template("Remove")
        
        templates = load_templates()
        assert "Keep" in templates
        assert "Remove" not in templates


class TestGetTemplateOptions:
    """Testes para get_template_options()."""

    def test_default_options(self, temp_templates_file):
        """Sem templates: mostra Padrão + Criar novo."""
        options = get_template_options()
        assert options[0] == DEFAULT_TEMPLATE_NAME
        assert options[-1] == CREATE_NEW_OPTION
        assert len(options) == 2

    def test_with_saved_templates(self, temp_templates_file):
        """Com templates: Padrão + salvos (sorted) + Criar novo."""
        save_template("Zeta", "[Z]")
        save_template("Alpha", "[A]")
        
        options = get_template_options()
        assert options == [DEFAULT_TEMPLATE_NAME, "Alpha", "Zeta", CREATE_NEW_OPTION]


class TestGetSyntaxForTemplate:
    """Testes para get_syntax_for_template()."""

    def test_get_default(self, temp_templates_file):
        """Retorna DEFAULT_SYNTAX para o template padrão."""
        result = get_syntax_for_template(DEFAULT_TEMPLATE_NAME)
        assert result == DEFAULT_SYNTAX

    def test_get_saved(self, temp_templates_file):
        """Retorna sintaxe de template salvo."""
        save_template("Custom", "[CUSTOM]_[NUM]")
        result = get_syntax_for_template("Custom")
        assert result == "[CUSTOM]_[NUM]"

    def test_get_nonexistent(self, temp_templates_file):
        """Retorna None para template inexistente."""
        result = get_syntax_for_template("Nope")
        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
