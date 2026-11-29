"""Entidade Pagamento e resumo financeiro de um contrato (valores em reais, Decimal)."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class Pagamento:
    contrato_id: int
    valor: Decimal
    data: date
    id: int | None = None


@dataclass(frozen=True)
class SaldoContrato:
    valor_cache: Decimal
    total_pago: Decimal
    valor_restante: Decimal
    sinal_exigido: Decimal
    sinal_quitado: bool
    quitado: bool
