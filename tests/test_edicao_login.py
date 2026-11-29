"""Editar e excluir apresentações (serviço e API) e login por sessão."""
from datetime import datetime
import pytest
from app import create_app
from app.dominio.apresentacao import Apresentacao
from app.dominio.servico import ErroDominio, NaoEncontrado
from tests.dobles import RepositorioMemoria, montar
from datetime import date

SHOW = {"local": "Salão", "inicio": "2027-03-20T20:00:00", "fim": "2027-03-20T22:00:00", "cache": 5000.0}


def ap(h1, h2, situacao="pendente", local="Salão", cache=1000.0):
    return Apresentacao(local, datetime(2027, 3, 20, h1), datetime(2027, 3, 20, h2), cache, situacao)


@pytest.fixture
def amb():
    return montar(date(2027, 2, 1))


def test_editar_altera_os_campos(amb):
    a = amb.agenda.cadastrar(ap(20, 22))
    r = amb.agenda.atualizar(a.id, ap(18, 19, "pendente", "Clube", 2500.0))
    assert (r.local, r.inicio.hour, r.cache, r.id) == ("Clube", 18, 2500.0, a.id)


def test_editar_nao_conflita_com_ele_mesmo(amb):
    a = amb.agenda.cadastrar(ap(20, 22, "confirmada"))
    assert amb.agenda.atualizar(a.id, ap(20, 22, "confirmada", "Outro")).local == "Outro"


def test_editar_para_confirmada_aplica_rn01(amb):
    amb.agenda.cadastrar(ap(20, 22, "confirmada"))
    b = amb.agenda.cadastrar(ap(18, 19))
    with pytest.raises(ErroDominio, match="Conflito"):
        amb.agenda.atualizar(b.id, ap(21, 23, "confirmada"))


@pytest.mark.parametrize("nova,msg", [(ap(22, 22), "inválidos"), (ap(20, 22, "cancelada"), "Situação")])
def test_editar_rejeita_dados_invalidos(amb, nova, msg):
    a = amb.agenda.cadastrar(ap(20, 22))
    with pytest.raises(ErroDominio, match=msg):
        amb.agenda.atualizar(a.id, nova)


def test_editar_e_excluir_bloqueados_com_contrato(amb):
    a = amb.agenda.cadastrar(ap(20, 22))
    amb.contratos.registrar(a.id, "casamento", "Silva")
    with pytest.raises(ErroDominio, match="contrato"):
        amb.agenda.atualizar(a.id, ap(18, 19))
    with pytest.raises(ErroDominio, match="contrato"):
        amb.agenda.excluir(a.id)


def test_editar_cancelada_e_inexistente(amb):
    a = amb.agenda.cadastrar(ap(20, 22))
    amb.agenda.cancelar(a.id)
    with pytest.raises(ErroDominio, match="cancelada"):
        amb.agenda.atualizar(a.id, ap(18, 19))
    with pytest.raises(NaoEncontrado):
        amb.agenda.atualizar(99, ap(18, 19))
    with pytest.raises(NaoEncontrado):
        amb.agenda.excluir(99)


def test_excluir_remove_da_agenda(amb):
    a = amb.agenda.cadastrar(ap(20, 22))
    amb.agenda.excluir(a.id)
    assert amb.agenda.listar() == []


# ---------- API ----------
@pytest.fixture
def client():
    return create_app(repositorio=RepositorioMemoria(), hoje=lambda: date(2027, 2, 1)).test_client()


def test_api_editar_e_excluir(client):
    i = client.post("/apresentacoes", json=SHOW).get_json()["id"]
    r = client.put(f"/apresentacoes/{i}", json={**SHOW, "local": "Novo", "situacao": "confirmada"})
    assert r.status_code == 200 and r.get_json()["local"] == "Novo"
    assert client.delete(f"/apresentacoes/{i}").status_code == 204
    assert client.get("/apresentacoes").get_json() == []


def test_api_editar_excluir_erros(client):
    assert client.put("/apresentacoes/99", json=SHOW).status_code == 404
    assert client.delete("/apresentacoes/99").status_code == 404
    i = client.post("/apresentacoes", json=SHOW).get_json()["id"]
    assert client.put(f"/apresentacoes/{i}", json={"local": "x"}).status_code == 400
    assert client.put(f"/apresentacoes/{i}", json={**SHOW, "fim": SHOW["inicio"]}).status_code == 409
    client.post("/contratos", json={"apresentacao_id": i, "tipo_evento": "outro", "contratante": "A"})
    assert client.delete(f"/apresentacoes/{i}").status_code == 409


# ---------- login ----------
@pytest.fixture
def seguro():
    return create_app(repositorio=RepositorioMemoria(), exigir_login=True).test_client()


def test_sem_login_a_api_e_protegida_mas_a_tela_nao(seguro):
    assert seguro.get("/apresentacoes").status_code == 401
    assert seguro.post("/contratos", json={}).status_code == 401
    assert seguro.get("/").status_code == 200
    assert seguro.get("/tipos-evento").status_code == 200
    assert seguro.get("/sessao").get_json()["autenticado"] is False


@pytest.mark.parametrize("corpo", [{}, {"usuario": "douglas", "senha": "errada"}, {"usuario": "x", "senha": "samba2026"}, ["lista"]])
def test_login_invalido(seguro, corpo):
    assert seguro.post("/login", json=corpo).status_code == 401


def test_login_acesso_e_logout(seguro):
    assert seguro.post("/login", json={"usuario": "douglas", "senha": "samba2026"}).status_code == 200
    assert seguro.get("/apresentacoes").status_code == 200
    s = seguro.get("/sessao").get_json()
    assert s["autenticado"] and s["usuario"] == "douglas"
    seguro.post("/logout")
    assert seguro.get("/apresentacoes").status_code == 401
