"""Casos de uso de contratação (H04, H05). Depende só de portas (Protocol) e da agenda."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Callable, Protocol

from app.dominio.contratacao.contrato import Contrato
from app.dominio.contratacao.politicas import CENTAVO, TIPOS_EVENTO, politica_para
from app.dominio.servico import ErroDominio, NaoEncontrado, ServicoAgenda


class RepositorioContratos(Protocol):
    def salvar_contrato(self, c: Contrato) -> Contrato: ...
    def buscar_contrato(self, id: int) -> Contrato | None: ...
    def listar_contratos(self) -> list[Contrato]: ...
    def atualizar_contrato(self, c: Contrato) -> None: ...


class ConsultaPagamentos(Protocol):
    """Porta para o módulo pagamentos: contratacao só precisa saber quanto já foi pago."""
    def total_pago(self, contrato_id: int) -> Decimal: ...


@dataclass(frozen=True)
class ResultadoCancelamento:
    contrato: Contrato
    total_pago: Decimal
    valor_retido: Decimal
    valor_a_devolver: Decimal


class ServicoContratos:
    def __init__(self, repo: RepositorioContratos, agenda: ServicoAgenda,
                 pagamentos: ConsultaPagamentos, hoje: Callable[[], date] = date.today):
        self._repo = repo
        self._agenda = agenda
        self._pagamentos = pagamentos
        self._hoje = hoje

    def registrar(self, apresentacao_id: int, tipo_evento: str, contratante: str) -> Contrato:
        if not contratante.strip():
            raise ErroDominio("Informe o contratante.")
        if tipo_evento not in TIPOS_EVENTO:
            raise ErroDominio("Tipo de evento inválido.")
        ap = self._agenda.obter(apresentacao_id)
        if ap.situacao == "cancelada":
            raise ErroDominio("Apresentação cancelada não pode ser contratada.")
        try:
            cache = Decimal(str(ap.cache)).quantize(CENTAVO, ROUND_HALF_UP)
        except InvalidOperation:
            raise ErroDominio("Cachê da apresentação inválido.") from None
        politica = politica_para(tipo_evento)
        contrato = Contrato(
            apresentacao_id=ap.id,
            tipo_evento=tipo_evento,
            contratante=contratante.strip(),
            valor_cache=cache,
            sinal_exigido=politica.sinal_exigido(cache),
            prazo_confirmacao=politica.prazo_confirmacao(ap.inicio.date()),
        )
        return self._repo.salvar_contrato(contrato)

    def obter(self, id: int) -> Contrato:
        c = self._repo.buscar_contrato(id)
        if c is None:
            raise NaoEncontrado("Contrato não encontrado.")
        return c

    def listar(self) -> list[Contrato]:
        return sorted(self._repo.listar_contratos(), key=lambda c: c.id)

    def confirmar(self, id: int) -> Contrato:
        """Confirma o contrato: transição válida (State), prazo, sinal pago por completo e sem conflito (RN01)."""
        with self._agenda.transacao_confirmacao():
            c = self.obter(id)
            proximo = c.estado.confirmar()
            if self._hoje() > c.prazo_confirmacao:
                raise ErroDominio("Prazo de confirmação do contrato vencido.")
            if self._pagamentos.total_pago(c.id) < c.sinal_exigido:
                raise ErroDominio("O sinal ainda não foi pago por completo.")
            self._agenda.confirmar(c.apresentacao_id)
            c.situacao = proximo.nome
            self._repo.atualizar_contrato(c)
            return c

    def cancelar(self, id: int) -> ResultadoCancelamento:
        """Cancela o contrato e a apresentação; a política do tipo de evento define o que é retido do sinal."""
        with self._agenda.transacao_confirmacao():
            c = self.obter(id)
            proximo = c.estado.cancelar()
            ap = self._agenda.obter(c.apresentacao_id)
            pago = self._pagamentos.total_pago(c.id)
            retido = politica_para(c.tipo_evento).valor_retido(pago, ap.inicio.date(), self._hoje())
            c.situacao = proximo.nome
            self._repo.atualizar_contrato(c)
            self._agenda.cancelar(c.apresentacao_id)
            return ResultadoCancelamento(c, pago, retido, pago - retido)
