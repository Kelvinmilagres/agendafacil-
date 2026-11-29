"""Padrão State do contrato (H04): transições válidas e inválidas por estado."""
import pytest
from app.dominio.contratacao.estados import estado_de
from app.dominio.servico import ErroDominio


@pytest.mark.parametrize("origem,destino", [
    ("aguardando_sinal", "confirmado"),
])
def test_confirmar_transicoes_validas(origem, destino):
    assert estado_de(origem).confirmar().nome == destino


@pytest.mark.parametrize("origem", ["confirmado", "cancelado"])
def test_confirmar_transicoes_invalidas(origem):
    with pytest.raises(ErroDominio):
        estado_de(origem).confirmar()


@pytest.mark.parametrize("origem", ["aguardando_sinal", "confirmado"])
def test_cancelar_transicoes_validas(origem):
    assert estado_de(origem).cancelar().nome == "cancelado"


def test_cancelar_contrato_ja_cancelado():
    with pytest.raises(ErroDominio, match="já está cancelado"):
        estado_de("cancelado").cancelar()


@pytest.mark.parametrize("nome,aceita", [("aguardando_sinal", True), ("confirmado", True), ("cancelado", False)])
def test_quais_estados_aceitam_pagamento(nome, aceita):
    assert estado_de(nome).aceita_pagamento is aceita


def test_situacao_desconhecida():
    with pytest.raises(ValueError):
        estado_de("arquivado")
