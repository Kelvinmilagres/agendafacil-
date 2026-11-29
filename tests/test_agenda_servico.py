"""Serviço da agenda sem banco e sem HTTP (dublê em memória)."""
from datetime import datetime
import pytest
from app.dominio.apresentacao import Apresentacao
from app.dominio.servico import ErroDominio, NaoEncontrado, ServicoAgenda
from tests.dobles import RepositorioMemoria


def ap(h1, h2, situacao="pendente", cache=1000.0, local="Salão"):
    return Apresentacao(local, datetime(2027, 3, 20, h1), datetime(2027, 3, 20, h2), cache, situacao)


@pytest.fixture
def agenda():
    return ServicoAgenda(RepositorioMemoria())


@pytest.mark.parametrize("a", [
    ap(20, 22, local=""),            # local vazio
    ap(22, 22),                      # fim igual ao início (limite)
    ap(23, 22),                      # fim antes do início
    ap(20, 22, cache=-0.01),         # cachê negativo (limite)
    ap(20, 22, cache=float("nan")),  # cachê não numérico
    ap(20, 22, cache=float("inf")),  # cachê infinito
])
def test_rejeita_dados_invalidos(agenda, a):
    with pytest.raises(ErroDominio):
        agenda.cadastrar(a)


def test_cache_zero_e_valido(agenda):
    assert agenda.cadastrar(ap(20, 22, cache=0.0)).id == 1


def test_lista_ordenada_por_inicio(agenda):
    agenda.cadastrar(ap(22, 23))
    agenda.cadastrar(ap(18, 19))
    assert [a.inicio.hour for a in agenda.listar()] == [18, 22]


def test_obter_inexistente(agenda):
    with pytest.raises(NaoEncontrado):
        agenda.obter(99)


def test_confirmar_aplica_rn01(agenda):
    agenda.cadastrar(ap(20, 22, "confirmada"))
    pendente = agenda.cadastrar(ap(21, 23))
    with pytest.raises(ErroDominio, match="Conflito"):
        agenda.confirmar(pendente.id)
    assert agenda.obter(pendente.id).situacao == "pendente"


def test_confirmar_sem_conflito_e_idempotente(agenda):
    a = agenda.cadastrar(ap(20, 22))
    assert agenda.confirmar(a.id).situacao == "confirmada"
    assert agenda.confirmar(a.id).situacao == "confirmada"


def test_cancelada_nao_pode_ser_confirmada(agenda):
    a = agenda.cadastrar(ap(20, 22))
    agenda.cancelar(a.id)
    with pytest.raises(ErroDominio, match="cancelada"):
        agenda.confirmar(a.id)


def test_cancelar_libera_o_horario(agenda):
    a = agenda.cadastrar(ap(20, 22, "confirmada"))
    agenda.cancelar(a.id)
    assert agenda.cadastrar(ap(20, 22, "confirmada")).id == 2
