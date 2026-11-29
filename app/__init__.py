"""AgendaFácil - fábrica da aplicação (composição dos módulos)."""
import os
from datetime import date
from flask import Flask
from app.persistencia.repositorio import RepositorioSQL
from app.dominio.servico import ServicoAgenda
from app.dominio.contratacao.servico import ServicoContratos
from app.dominio.pagamentos.servico import ServicoPagamentos
from app.web.rotas import criar_blueprint


def create_app(database_url: str | None = None, hoje=date.today, repositorio=None,
               exigir_login: bool | None = None) -> Flask:
    """`hoje` e `repositorio` existem para os testes (relógio fixo e dublê de repositório)."""
    app = Flask(__name__, static_folder=None)
    app.secret_key = os.environ.get("AGENDAFACIL_SECRET") or os.urandom(24)
    if exigir_login is None:
        exigir_login = os.environ.get("AGENDAFACIL_LOGIN", "on").lower() != "off"
    url = database_url or os.environ.get("DATABASE_URL", "sqlite:///agendafacil.db")
    repo = repositorio if repositorio is not None else RepositorioSQL(url)
    agenda = ServicoAgenda(repo)
    pagamentos = ServicoPagamentos(repo, hoje)
    contratos = ServicoContratos(repo, agenda, pagamentos, hoje)
    app.register_blueprint(criar_blueprint(agenda, contratos, pagamentos, exigir_login))
    return app
