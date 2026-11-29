"""Casos de uso da agenda. Depende só da interface Repositorio (porta)."""
from math import isfinite
from contextlib import nullcontext
from typing import Protocol
from app.dominio.apresentacao import Apresentacao
from app.dominio.conflitos import ha_conflito


class Repositorio(Protocol):
    def salvar(self, a: Apresentacao) -> Apresentacao: ...
    def listar(self) -> list[Apresentacao]: ...
    def buscar(self, id: int) -> Apresentacao | None: ...
    def atualizar(self, a: Apresentacao) -> None: ...
    def excluir(self, id: int) -> None: ...
    def tem_contrato(self, apresentacao_id: int) -> bool: ...
    def transacao_confirmacao(self): ...


class ErroDominio(Exception):
    pass


class NaoEncontrado(ErroDominio):
    pass


class ServicoAgenda:
    def __init__(self, repo: Repositorio):
        self._repo = repo

    def transacao_confirmacao(self):
        operacao = getattr(self._repo, "transacao_confirmacao", None)
        return operacao() if operacao is not None else nullcontext()

    def cadastrar(self, a: Apresentacao) -> Apresentacao:
        self._validar(a)
        if a.situacao not in ("pendente", "confirmada"):
            raise ErroDominio("Situação inválida.")
        with self.transacao_confirmacao() if a.situacao == "confirmada" else nullcontext():
            if a.situacao == "confirmada" and ha_conflito(a, self._repo.listar()):
                raise ErroDominio("Conflito de horário com outro show confirmado.")
            return self._repo.salvar(a)

    @staticmethod
    def _validar(a: Apresentacao) -> None:
        if (not a.local or a.inicio.tzinfo is not None or a.fim.tzinfo is not None
                or a.fim <= a.inicio or not isfinite(a.cache) or a.cache < 0):
            raise ErroDominio("Dados da apresentação inválidos.")

    def atualizar(self, id: int, nova: Apresentacao) -> Apresentacao:
        """Edita uma apresentação (RN01 continua valendo; com contrato, só depois de cancelá-lo)."""
        with self.transacao_confirmacao():
            atual = self.obter(id)
            if atual.situacao == "cancelada":
                raise ErroDominio("Apresentação cancelada não pode ser editada.")
            if self._repo.tem_contrato(id):
                raise ErroDominio("Apresentação com contrato não pode ser editada; cancele o contrato antes.")
            self._validar(nova)
            if nova.situacao not in ("pendente", "confirmada"):
                raise ErroDominio("Situação inválida.")
            nova.id = id
            if nova.situacao == "confirmada" and ha_conflito(nova, [x for x in self._repo.listar() if x.id != id]):
                raise ErroDominio("Conflito de horário com outro show confirmado.")
            self._repo.atualizar(nova)
            return nova

    def excluir(self, id: int) -> None:
        with self.transacao_confirmacao():
            self.obter(id)
            if self._repo.tem_contrato(id):
                raise ErroDominio("Apresentação com contrato não pode ser excluída.")
            self._repo.excluir(id)

    def listar(self) -> list[Apresentacao]:
        return sorted(self._repo.listar(), key=lambda x: x.inicio)

    def obter(self, id: int) -> Apresentacao:
        a = self._repo.buscar(id)
        if a is None:
            raise NaoEncontrado("Apresentação não encontrada.")
        return a

    def confirmar(self, id: int) -> Apresentacao:
        """Confirma a apresentação aplicando RN01 (sem conflito com outro show confirmado)."""
        with self.transacao_confirmacao():
            a = self.obter(id)
            if a.situacao == "cancelada":
                raise ErroDominio("Apresentação cancelada não pode ser confirmada.")
            if a.situacao != "confirmada":
                outras = [x for x in self._repo.listar() if x.id != a.id]
                if ha_conflito(a, outras):
                    raise ErroDominio("Conflito de horário com outro show confirmado.")
                a.situacao = "confirmada"
                self._repo.atualizar(a)
            return a

    def cancelar(self, id: int) -> Apresentacao:
        with self.transacao_confirmacao():
            a = self.obter(id)
            a.situacao = "cancelada"
            self._repo.atualizar(a)
            return a
