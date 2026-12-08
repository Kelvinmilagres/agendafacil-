"""Políticas de contratação por tipo de evento (RN02 a RN04; ADR-004).

Segredo do módulo: quanto de sinal se exige, até quando o contrato pode ser confirmado
e quanto do sinal é retido no cancelamento. Cada tipo de evento é uma classe; mudar a
regra de um tipo altera só a classe dele.

ATENÇÃO: os valores abaixo são provisórios (o cliente marcou essas regras como "a confirmar").
Confira com o texto de RN02 a RN04 da Etapa 1 antes de apresentar.
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Protocol

CENTAVO = Decimal("0.01")


class PoliticaContratacao(Protocol):
    def sinal_exigido(self, cache: Decimal) -> Decimal: ...
    def prazo_confirmacao(self, data_evento: date) -> date: ...
    def valor_retido(self, sinal_pago: Decimal, data_evento: date, hoje: date) -> Decimal: ...


class _PoliticaPercentual:
    """Base comum: sinal como percentual do cachê, prazo e janela de cancelamento em dias."""
    percentual_sinal: Decimal
    dias_prazo_confirmacao: int
    dias_cancelamento_sem_retencao: int

    def sinal_exigido(self, cache: Decimal) -> Decimal:
        return (cache * self.percentual_sinal).quantize(CENTAVO, ROUND_HALF_UP)

    def prazo_confirmacao(self, data_evento: date) -> date:
        return data_evento - timedelta(days=self.dias_prazo_confirmacao)

    def valor_retido(self, sinal_pago: Decimal, data_evento: date, hoje: date) -> Decimal:
        antecedencia = (data_evento - hoje).days
        if antecedencia >= self.dias_cancelamento_sem_retencao:
            return Decimal("0.00")
        return sinal_pago


class PoliticaCasamento(_PoliticaPercentual):
    percentual_sinal = Decimal("0.50")
    dias_prazo_confirmacao = 30
    dias_cancelamento_sem_retencao = 30


class PoliticaFormatura(_PoliticaPercentual):
    percentual_sinal = Decimal("0.40")
    dias_prazo_confirmacao = 21
    dias_cancelamento_sem_retencao = 15


class PoliticaOutro(_PoliticaPercentual):
    percentual_sinal = Decimal("0.40")
    dias_prazo_confirmacao = 7
    dias_cancelamento_sem_retencao = 7


POLITICAS: dict[str, PoliticaContratacao] = {
    "casamento": PoliticaCasamento(),
    "formatura": PoliticaFormatura(),
    "outro": PoliticaOutro(),
}

TIPOS_EVENTO = tuple(POLITICAS)


def politica_para(tipo_evento: str) -> PoliticaContratacao:
    try:
        return POLITICAS[tipo_evento]
    except KeyError:
        raise ValueError(f"Tipo de evento desconhecido: {tipo_evento}") from None

