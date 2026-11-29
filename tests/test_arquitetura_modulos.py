"""Regras de dependência entre módulos do domínio (Template 15): pagamentos -> contratacao, nunca o contrário."""
import pathlib
import re

DOMINIO = pathlib.Path(__file__).resolve().parent.parent / "app" / "dominio"


def _importa(pasta: str, modulo: str) -> list[str]:
    padrao = re.compile(rf"^\s*(from|import)\s+{re.escape(modulo)}", re.M)
    return [str(p) for p in (DOMINIO / pasta).rglob("*.py") if padrao.search(p.read_text(encoding="utf-8"))]


def test_contratacao_nao_depende_de_pagamentos():
    assert _importa("contratacao", "app.dominio.pagamentos") == []


def test_pagamentos_so_usa_a_entidade_de_contratacao():
    usos = re.compile(r"^\s*from\s+app\.dominio\.contratacao\.(\w+)", re.M)
    modulos = {m for p in (DOMINIO / "pagamentos").rglob("*.py") for m in usos.findall(p.read_text(encoding="utf-8"))}
    assert modulos <= {"contrato"}
