"""Casos de uso de pagamentos (H06; RN05). Depende só de portas e da entidade Contrato."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Callable, Protocol

from app.dominio.contratacao.contrato import Contrato
from app.dominio.pagamentos.calculo import CENTAVO, total_pago, valor_restante
from app.dominio.pagamentos.pagamento import Pagamento, SaldoContrato
from app.dominio.servico import ErroDominio, NaoEncontrado


class RepositorioPagamentos(Protocol):
    def buscar_contrato(self, id: int) -> Contrato | None: ...
    def salvar_pagamento(self, p: Pagamento) -> Pagamento: ...
    def listar_pagamentos(self, contrato_id: int) -> list[Pagamento]: ...


class ServicoPagamentos:
    def __init__(self, repo: RepositorioPagamentos, hoje: Callable[[], date] = date.today):
        self._repo = repo
        self._hoje = hoje

    def registrar(self, contrato_id: int, valor: Decimal) -> SaldoContrato:
        contrato = self._contrato(contrato_id)
        if not contrato.estado.aceita_pagamento:
            raise ErroDominio("Contrato cancelado não recebe pagamentos.")
        if not valor.is_finite():
            raise ErroDominio("Valor do pagamento inválido.")
        try:
            valor = valor.quantize(CENTAVO, ROUND_HALF_UP)
        except InvalidOperation:
            raise ErroDominio("Valor do pagamento inválido.") from None
        if valor <= 0:
            raise ErroDominio("O valor do pagamento deve ser maior que zero.")
        if valor > valor_restante(contrato.valor_cache, self._valores(contrato_id)):
            raise ErroDominio("O pagamento excede o valor restante do cachê.")
        self._repo.salvar_pagamento(Pagamento(contrato_id, valor, self._hoje()))
        return self.saldo(contrato_id)

    def total_pago(self, contrato_id: int) -> Decimal:
        return total_pago(self._valores(contrato_id))

    def saldo(self, contrato_id: int) -> SaldoContrato:
        contrato = self._contrato(contrato_id)
        pago = self.total_pago(contrato_id)
        restante = valor_restante(contrato.valor_cache, self._valores(contrato_id))
        return SaldoContrato(
            valor_cache=contrato.valor_cache,
            total_pago=pago,
            valor_restante=restante,
            sinal_exigido=contrato.sinal_exigido,
            sinal_quitado=pago >= contrato.sinal_exigido,
            quitado=restante == 0,
        )

    def _contrato(self, contrato_id: int) -> Contrato:
        c = self._repo.buscar_contrato(contrato_id)
        if c is None:
            raise NaoEncontrado("Contrato não encontrado.")
        return c

    def _valores(self, contrato_id: int) -> list[Decimal]:
        return [p.valor for p in self._repo.listar_pagamentos(contrato_id)]
