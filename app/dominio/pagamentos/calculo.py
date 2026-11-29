"""RN05: cálculo do valor restante do cachê (segredo do módulo pagamentos)."""
from decimal import Decimal
from typing import Iterable

CENTAVO = Decimal("0.01")


def total_pago(valores: Iterable[Decimal]) -> Decimal:
    return sum(valores, Decimal("0.00"))


def valor_restante(cache: Decimal, valores: Iterable[Decimal]) -> Decimal:
    """Restante = cachê acordado menos a soma dos pagamentos registrados."""
    return cache - total_pago(valores)
