"""Testes críticos com MySQL de testes, executados pelo pipeline."""
import os

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy import create_engine

from app.persistencia.repositorio import Base
from tests.test_concorrencia_integracao import executar_confirmacoes_concorrentes


def test_confirmacoes_simultaneas_mysql():
    url = os.environ.get("MYSQL_TEST_URL")
    if not url:
        pytest.skip("Defina MYSQL_TEST_URL para executar os testes de integração com MySQL.")
    banco = make_url(url)
    if banco.get_backend_name() not in ("mysql", "mariadb"):
        raise ValueError("MYSQL_TEST_URL precisa apontar para MySQL/MariaDB.")
    if not (banco.database or "").startswith("agendafacil_test"):
        raise ValueError("Use apenas um banco de testes cujo nome comece com agendafacil_test.")

    engine = create_engine(url)
    try:
        Base.metadata.drop_all(engine)
        executar_confirmacoes_concorrentes(url)
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
