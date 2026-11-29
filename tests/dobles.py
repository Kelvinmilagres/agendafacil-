"""Dublê de repositório em memória: permite testar serviços sem banco nem HTTP (ADR-002)."""
from datetime import date
from contextlib import contextmanager
from threading import RLock
from types import SimpleNamespace
from app.dominio.apresentacao import Apresentacao
from app.dominio.contratacao.contrato import Contrato
from app.dominio.contratacao.servico import ServicoContratos
from app.dominio.pagamentos.pagamento import Pagamento
from app.dominio.pagamentos.servico import ServicoPagamentos
from app.dominio.servico import ServicoAgenda


class RepositorioMemoria:
    def __init__(self):
        self._apresentacoes: dict[int, Apresentacao] = {}
        self._contratos: dict[int, Contrato] = {}
        self._pagamentos: list[Pagamento] = []
        self._lock = RLock()

    @contextmanager
    def transacao_confirmacao(self):
        with self._lock:
            yield

    def salvar(self, a):
        a.id = len(self._apresentacoes) + 1
        self._apresentacoes[a.id] = a
        return a

    def listar(self):
        return list(self._apresentacoes.values())

    def buscar(self, id):
        return self._apresentacoes.get(id)

    def atualizar(self, a):
        self._apresentacoes[a.id] = a

    def excluir(self, id):
        self._apresentacoes.pop(id, None)

    def tem_contrato(self, apresentacao_id):
        return any(c.apresentacao_id == apresentacao_id for c in self._contratos.values())

    def salvar_contrato(self, c):
        c.id = len(self._contratos) + 1
        self._contratos[c.id] = c
        return c

    def buscar_contrato(self, id):
        return self._contratos.get(id)

    def listar_contratos(self):
        return list(self._contratos.values())

    def atualizar_contrato(self, c):
        self._contratos[c.id] = c

    def salvar_pagamento(self, p):
        p.id = len(self._pagamentos) + 1
        self._pagamentos.append(p)
        return p

    def listar_pagamentos(self, contrato_id):
        return [p for p in self._pagamentos if p.contrato_id == contrato_id]


def montar(hoje: date) -> SimpleNamespace:
    """Serviços ligados ao repositório em memória, com relógio controlado pelo teste (`estado.hoje`)."""
    estado = SimpleNamespace(hoje=hoje)

    def relogio() -> date:
        return estado.hoje

    repo = RepositorioMemoria()
    agenda = ServicoAgenda(repo)
    pagamentos = ServicoPagamentos(repo, relogio)
    contratos = ServicoContratos(repo, agenda, pagamentos, relogio)
    return SimpleNamespace(repo=repo, agenda=agenda, contratos=contratos,
                           pagamentos=pagamentos, estado=estado)
