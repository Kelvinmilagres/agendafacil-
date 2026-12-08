"""Módulo contratacao: políticas por tipo de evento (Strategy) e casos de uso (H04, H05)."""
from datetime import date, datetime
from decimal import Decimal
import pytest
from app.dominio.apresentacao import Apresentacao
from app.dominio.contratacao.politicas import (
    PoliticaCasamento, PoliticaFormatura, PoliticaOutro, TIPOS_EVENTO, politica_para)
from app.dominio.servico import ErroDominio, NaoEncontrado
from tests.dobles import montar

EVENTO = date(2027, 3, 20)


def D(x: str) -> Decimal:
    return Decimal(x)


# ---------- políticas ----------
def test_sinal_por_tipo_de_evento():
    assert PoliticaCasamento().sinal_exigido(D("5000")) == D("2500.00")
    assert PoliticaFormatura().sinal_exigido(D("5000")) == D("2000.00")
    assert PoliticaOutro().sinal_exigido(D("5000")) == D("2000.00")


def test_sinal_arredonda_meio_centavo_para_cima():
    assert PoliticaFormatura().sinal_exigido(D("100.05")) == D("40.02")  # 40,020 -> 40,02


@pytest.mark.parametrize("politica,esperado", [
    (PoliticaCasamento(), date(2027, 2, 18)),   # 30 dias antes
    (PoliticaFormatura(), date(2027, 2, 27)),   # 21 dias antes
    (PoliticaOutro(), date(2027, 3, 13)),       # 7 dias antes
])
def test_prazo_de_confirmacao(politica, esperado):
    assert politica.prazo_confirmacao(EVENTO) == esperado


@pytest.mark.parametrize("politica,dias,retido", [
    (PoliticaCasamento(), 30, False),   # limite: exatamente 30 dias, sem retenção
    (PoliticaCasamento(), 29, True),    # um dia a menos, retém o sinal
    (PoliticaFormatura(), 15, False),
    (PoliticaFormatura(), 14, True),
    (PoliticaOutro(), 7, False),
    (PoliticaOutro(), 6, True),
])
def test_retencao_do_sinal_no_cancelamento(politica, dias, retido):
    hoje = date.fromordinal(EVENTO.toordinal() - dias)
    esperado = D("700.00") if retido else D("0.00")
    assert politica.valor_retido(D("700.00"), EVENTO, hoje) == esperado


def test_politica_por_tipo_e_tipo_desconhecido():
    assert isinstance(politica_para("casamento"), PoliticaCasamento)
    assert TIPOS_EVENTO == ("casamento", "formatura", "outro")
    with pytest.raises(ValueError):
        politica_para("batizado")


# ---------- casos de uso ----------
@pytest.fixture
def amb():
    return montar(date(2027, 2, 1))


def novo_show(amb, cache=5000.0, situacao="pendente", h1=20, h2=22):
    return amb.agenda.cadastrar(Apresentacao(
        "Salão Fictício", datetime(2027, 3, 20, h1), datetime(2027, 3, 20, h2), cache, situacao))


def test_registrar_calcula_sinal_e_prazo(amb):
    c = amb.contratos.registrar(novo_show(amb).id, "casamento", "  Família Silva ")
    assert (c.contratante, c.valor_cache, c.sinal_exigido) == ("Família Silva", D("5000.00"), D("2500.00"))
    assert c.prazo_confirmacao == date(2027, 2, 18) and c.situacao == "aguardando_sinal"


@pytest.mark.parametrize("tipo,contratante", [("casamento", "   "), ("batizado", "Fulano")])
def test_registrar_rejeita_dados_invalidos(amb, tipo, contratante):
    with pytest.raises(ErroDominio):
        amb.contratos.registrar(novo_show(amb).id, tipo, contratante)


def test_registrar_apresentacao_inexistente_ou_cancelada(amb):
    with pytest.raises(NaoEncontrado):
        amb.contratos.registrar(99, "casamento", "Fulano")
    show = novo_show(amb)
    amb.agenda.cancelar(show.id)
    with pytest.raises(ErroDominio, match="cancelada"):
        amb.contratos.registrar(show.id, "casamento", "Fulano")


def test_registrar_cache_fora_da_faixa_monetaria(amb):
    show = novo_show(amb, cache=1e30)
    with pytest.raises(ErroDominio, match="Cachê"):
        amb.contratos.registrar(show.id, "casamento", "Fulano")


def test_obter_e_listar(amb):
    a = amb.contratos.registrar(novo_show(amb).id, "casamento", "A")
    b = amb.contratos.registrar(novo_show(amb, h1=18, h2=19).id, "formatura", "B")
    assert [c.id for c in amb.contratos.listar()] == [a.id, b.id]
    with pytest.raises(NaoEncontrado):
        amb.contratos.obter(99)


def test_confirmar_exige_sinal_completo(amb):
    c = amb.contratos.registrar(novo_show(amb).id, "casamento", "A")  # sinal 2.500,00
    with pytest.raises(ErroDominio, match="sinal"):
        amb.contratos.confirmar(c.id)
    amb.pagamentos.registrar(c.id, D("2499.99"))  # limite: 1 centavo a menos
    with pytest.raises(ErroDominio, match="sinal"):
        amb.contratos.confirmar(c.id)
    amb.pagamentos.registrar(c.id, D("0.01"))     # limite: sinal exato
    assert amb.contratos.confirmar(c.id).situacao == "confirmado"
    assert amb.agenda.obter(c.apresentacao_id).situacao == "confirmada"


def test_confirmar_respeita_o_prazo(amb):
    c = amb.contratos.registrar(novo_show(amb).id, "casamento", "A")  # prazo 18/02/2027
    amb.pagamentos.registrar(c.id, D("2500"))
    amb.estado.hoje = date(2027, 2, 19)  # um dia depois do prazo
    with pytest.raises(ErroDominio, match="Prazo"):
        amb.contratos.confirmar(c.id)
    amb.estado.hoje = date(2027, 2, 18)  # limite: último dia
    assert amb.contratos.confirmar(c.id).situacao == "confirmado"


def test_confirmar_aplica_conflito_da_agenda(amb):
    novo_show(amb, situacao="confirmada", h1=20, h2=22)
    c = amb.contratos.registrar(novo_show(amb, h1=21, h2=23).id, "outro", "A")
    amb.pagamentos.registrar(c.id, D("2000"))
    with pytest.raises(ErroDominio, match="Conflito"):
        amb.contratos.confirmar(c.id)
    assert amb.contratos.obter(c.id).situacao == "aguardando_sinal"


def test_confirmar_contrato_ja_confirmado(amb):
    c = amb.contratos.registrar(novo_show(amb).id, "outro", "A")
    amb.pagamentos.registrar(c.id, D("2000"))
    amb.contratos.confirmar(c.id)
    with pytest.raises(ErroDominio, match="não está aguardando"):
        amb.contratos.confirmar(c.id)


def test_cancelar_antes_da_janela_devolve_o_sinal(amb):
    c = amb.contratos.registrar(novo_show(amb).id, "casamento", "A")
    amb.pagamentos.registrar(c.id, D("2500"))
    r = amb.contratos.cancelar(c.id)  # hoje 01/02: 47 dias de antecedência
    assert (r.total_pago, r.valor_retido, r.valor_a_devolver) == (D("2500.00"), D("0.00"), D("2500.00"))
    assert r.contrato.situacao == "cancelado"
    assert amb.agenda.obter(c.apresentacao_id).situacao == "cancelada"


def test_cancelar_dentro_da_janela_retem_o_sinal(amb):
    c = amb.contratos.registrar(novo_show(amb).id, "casamento", "A")
    amb.pagamentos.registrar(c.id, D("2500"))
    amb.estado.hoje = date(2027, 2, 19)  # 29 dias antes do evento
    r = amb.contratos.cancelar(c.id)
    assert (r.valor_retido, r.valor_a_devolver) == (D("2500.00"), D("0.00"))


def test_cancelar_duas_vezes(amb):
    c = amb.contratos.registrar(novo_show(amb).id, "casamento", "A")
    amb.contratos.cancelar(c.id)
    with pytest.raises(ErroDominio, match="já está cancelado"):
        amb.contratos.cancelar(c.id)
