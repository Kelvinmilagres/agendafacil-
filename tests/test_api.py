"""Camada web: HTTP/JSON de ponta a ponta com repositório em memória (sem banco)."""
from datetime import date
import pytest
from app import create_app
from tests.dobles import RepositorioMemoria

SHOW = {"local": "Salão Fictício", "inicio": "2027-03-20T20:00:00",
        "fim": "2027-03-20T22:00:00", "cache": 5000.0}


@pytest.fixture
def ctx():
    estado = {"hoje": date(2027, 2, 1)}
    app = create_app(repositorio=RepositorioMemoria(), hoje=lambda: estado["hoje"])
    return app.test_client(), estado


def contratar(client, tipo="casamento"):
    ap = client.post("/apresentacoes", json=SHOW).get_json()["id"]
    return client.post("/contratos", json={"apresentacao_id": ap, "tipo_evento": tipo,
                                           "contratante": "Família Silva"}).get_json()


def test_tela_inicial_e_tipos_de_evento(ctx):
    client, _ = ctx
    r = client.get("/")
    assert r.status_code == 200 and "AgendaFácil" in r.get_data(as_text=True)
    assert client.get("/tipos-evento").get_json() == ["casamento", "formatura", "outro"]
    assert client.get("/saude").get_json() == {"status": "ok"}


def test_fluxo_contrato_sinal_confirmacao_e_quitacao(ctx):
    client, _ = ctx
    c = contratar(client)
    assert (c["sinal_exigido"], c["prazo_confirmacao"], c["situacao"]) == (2500.0, "2027-02-18", "aguardando_sinal")
    assert client.post(f"/contratos/{c['id']}/confirmar").status_code == 409  # sem sinal
    s = client.post(f"/contratos/{c['id']}/pagamentos", json={"valor": 2500}).get_json()
    assert s["sinal_quitado"] and s["valor_restante"] == 2500.0
    assert client.post(f"/contratos/{c['id']}/confirmar").get_json()["situacao"] == "confirmado"
    assert client.get("/apresentacoes").get_json()[0]["situacao"] == "confirmada"
    assert client.post(f"/contratos/{c['id']}/pagamentos", json={"valor": 2500.01}).status_code == 409
    assert client.post(f"/contratos/{c['id']}/pagamentos", json={"valor": "2500"}).get_json()["quitado"]
    assert client.get(f"/contratos/{c['id']}/saldo").get_json()["valor_restante"] == 0.0
    listado = client.get("/contratos").get_json()
    assert [x["id"] for x in listado] == [c["id"]] and listado[0]["quitado"]


def test_cancelamento_informa_retencao(ctx):
    client, estado = ctx
    c = contratar(client)
    client.post(f"/contratos/{c['id']}/pagamentos", json={"valor": 2500})
    estado["hoje"] = date(2027, 3, 10)  # 10 dias antes: dentro da janela de retenção
    r = client.post(f"/contratos/{c['id']}/cancelar").get_json()
    assert (r["valor_retido"], r["valor_a_devolver"], r["contrato"]["situacao"]) == (2500.0, 0.0, "cancelado")
    assert client.get("/apresentacoes").get_json()[0]["situacao"] == "cancelada"
    assert client.post(f"/contratos/{c['id']}/cancelar").status_code == 409


def test_conflito_e_bloqueado_com_409(ctx):
    client, _ = ctx
    client.post("/apresentacoes", json={**SHOW, "situacao": "confirmada"})
    r = client.post("/apresentacoes", json={**SHOW, "situacao": "confirmada",
                                            "inicio": "2027-03-20T21:00:00", "fim": "2027-03-20T23:00:00"})
    assert r.status_code == 409 and "Conflito" in r.get_json()["erro"]


@pytest.mark.parametrize("caminho,corpo", [
    ("/apresentacoes", {"local": "X"}),
    ("/apresentacoes", {**SHOW, "inicio": "ontem"}),
    ("/apresentacoes", {**SHOW, "cache": None}),
    ("/apresentacoes", ["não", "é", "objeto"]),
    ("/contratos", {"tipo_evento": "casamento", "contratante": "A"}),
    ("/contratos", {"apresentacao_id": "abc", "tipo_evento": "casamento", "contratante": "A"}),
    ("/contratos/1/pagamentos", {}),
    ("/contratos/1/pagamentos", {"valor": "abc"}),
    ("/contratos/1/pagamentos", {"valor": True}),
])
def test_requisicoes_invalidas_retornam_400(ctx, caminho, corpo):
    client, _ = ctx
    assert client.post(caminho, json=corpo).status_code == 400


@pytest.mark.parametrize("metodo,caminho,corpo", [
    ("post", "/contratos", {"apresentacao_id": 99, "tipo_evento": "casamento", "contratante": "A"}),
    ("get", "/contratos/99/saldo", None),
    ("post", "/contratos/99/pagamentos", {"valor": 10}),
    ("post", "/contratos/99/confirmar", None),
    ("post", "/contratos/99/cancelar", None),
])
def test_recursos_inexistentes_retornam_404(ctx, metodo, caminho, corpo):
    client, _ = ctx
    assert getattr(client, metodo)(caminho, json=corpo).status_code == 404
