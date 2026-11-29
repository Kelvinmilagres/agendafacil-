"""Módulo pagamentos (H06; RN05): valor restante do cachê."""
from datetime import date, datetime
from decimal import Decimal
import pytest
from app.dominio.apresentacao import Apresentacao
from app.dominio.pagamentos.calculo import total_pago, valor_restante
from app.dominio.servico import ErroDominio, NaoEncontrado
from tests.dobles import montar


def D(x: str) -> Decimal:
    return Decimal(x)


# ---------- cálculo puro (RN05) ----------
def test_sem_pagamentos_o_restante_e_o_cache():
    assert total_pago([]) == D("0.00")
    assert valor_restante(D("3000.00"), []) == D("3000.00")


def test_restante_e_cache_menos_soma_dos_pagamentos():
    assert valor_restante(D("3000.00"), [D("1000.00"), D("0.50")]) == D("1999.50")


def test_restante_zero_quando_quitado():
    assert valor_restante(D("3000.00"), [D("3000.00")]) == D("0.00")


# ---------- casos de uso ----------
@pytest.fixture
def amb():
    a = montar(date(2027, 2, 1))
    show = a.agenda.cadastrar(Apresentacao(
        "Salão Fictício", datetime(2027, 3, 20, 20), datetime(2027, 3, 20, 22), 3000.0))
    a.contrato = a.contratos.registrar(show.id, "casamento", "Família Silva")  # sinal 1.500,00
    return a


def test_registrar_atualiza_o_saldo(amb):
    s = amb.pagamentos.registrar(amb.contrato.id, D("1000"))
    assert (s.total_pago, s.valor_restante) == (D("1000.00"), D("2000.00"))
    assert not s.sinal_quitado and not s.quitado


def test_sinal_quitado_no_valor_exato(amb):
    assert not amb.pagamentos.registrar(amb.contrato.id, D("1499.99")).sinal_quitado
    assert amb.pagamentos.registrar(amb.contrato.id, D("0.01")).sinal_quitado


def test_pagamento_igual_ao_restante_quita(amb):
    s = amb.pagamentos.registrar(amb.contrato.id, D("3000"))
    assert s.quitado and s.valor_restante == D("0.00")


def test_pagamento_acima_do_restante_e_recusado(amb):
    amb.pagamentos.registrar(amb.contrato.id, D("2999.99"))
    with pytest.raises(ErroDominio, match="excede"):
        amb.pagamentos.registrar(amb.contrato.id, D("0.02"))  # limite: restante é 0,01
    assert amb.pagamentos.saldo(amb.contrato.id).valor_restante == D("0.01")


@pytest.mark.parametrize("valor", ["0", "-1", "0.004", "NaN", "Infinity", "1E+30"])
def test_valores_invalidos_sao_recusados(amb, valor):
    with pytest.raises(ErroDominio):
        amb.pagamentos.registrar(amb.contrato.id, D(valor))


def test_menor_pagamento_aceito_e_arredondamento(amb):
    assert amb.pagamentos.registrar(amb.contrato.id, D("0.01")).total_pago == D("0.01")
    assert amb.pagamentos.registrar(amb.contrato.id, D("10.005")).total_pago == D("10.02")  # 10,01 + 0,01


def test_contrato_cancelado_nao_recebe_pagamento(amb):
    amb.contratos.cancelar(amb.contrato.id)
    with pytest.raises(ErroDominio, match="cancelado"):
        amb.pagamentos.registrar(amb.contrato.id, D("100"))


def test_contrato_inexistente(amb):
    with pytest.raises(NaoEncontrado):
        amb.pagamentos.registrar(99, D("100"))
    with pytest.raises(NaoEncontrado):
        amb.pagamentos.saldo(99)
