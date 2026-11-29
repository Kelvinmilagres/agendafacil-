"""Padrão State para a situação do contrato (H04; RN02).

Cada estado define quais transições são válidas e se aceita pagamentos. Estados:
aguardando_sinal -> confirmado -> cancelado (também é possível cancelar direto do aguardando_sinal).
As condições de negócio da transição (sinal pago, prazo, conflito de agenda) ficam no serviço.
"""
from app.dominio.servico import ErroDominio


class EstadoContrato:
    nome: str
    aceita_pagamento: bool = True

    def confirmar(self) -> "EstadoContrato":
        raise ErroDominio("O contrato não está aguardando confirmação.")

    def cancelar(self) -> "EstadoContrato":
        return Cancelado()


class AguardandoSinal(EstadoContrato):
    nome = "aguardando_sinal"

    def confirmar(self) -> EstadoContrato:
        return Confirmado()


class Confirmado(EstadoContrato):
    nome = "confirmado"


class Cancelado(EstadoContrato):
    nome = "cancelado"
    aceita_pagamento = False

    def confirmar(self) -> EstadoContrato:
        raise ErroDominio("Contrato cancelado não pode ser confirmado.")

    def cancelar(self) -> EstadoContrato:
        raise ErroDominio("O contrato já está cancelado.")


_ESTADOS = {e.nome: e for e in (AguardandoSinal(), Confirmado(), Cancelado())}


def estado_de(nome: str) -> EstadoContrato:
    try:
        return _ESTADOS[nome]
    except KeyError:
        raise ValueError(f"Situação de contrato desconhecida: {nome}") from None
