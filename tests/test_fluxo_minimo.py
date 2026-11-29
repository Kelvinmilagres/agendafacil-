"""Fluxo ponta a ponta: HTTP -> domínio -> persistência (banco SQLite em memória)."""
import pytest
from app import create_app


@pytest.fixture
def client():
    return create_app("sqlite:///:memory:").test_client()


PAYLOAD = {"local": "Salão Fictício", "inicio": "2026-12-05T20:00:00",
           "fim": "2026-12-05T23:00:00", "cache": 1500.0, "situacao": "confirmada"}


def test_cadastra_e_lista(client):
    assert client.post("/apresentacoes", json=PAYLOAD).status_code == 201
    r = client.get("/apresentacoes")
    assert r.status_code == 200 and r.get_json()[0]["local"] == "Salão Fictício"


def test_bloqueia_conflito(client):
    client.post("/apresentacoes", json=PAYLOAD)
    r = client.post("/apresentacoes", json={**PAYLOAD, "inicio": "2026-12-05T22:00:00",
                                            "fim": "2026-12-06T01:00:00"})
    assert r.status_code == 409


def test_fluxo_completo_com_banco_sqlite():
    """Contrato, sinal, confirmação e cancelamento passando pela persistência real (SQLite em memória)."""
    from datetime import date
    client = create_app("sqlite:///:memory:", hoje=lambda: date(2027, 2, 1)).test_client()
    ap = client.post("/apresentacoes", json={"local": "Salão Fictício", "inicio": "2027-03-20T20:00:00",
                                             "fim": "2027-03-20T22:00:00", "cache": 5000.0}).get_json()["id"]
    c = client.post("/contratos", json={"apresentacao_id": ap, "tipo_evento": "casamento",
                                        "contratante": "Família Silva"}).get_json()
    assert c["sinal_exigido"] == 2500.0 and c["prazo_confirmacao"] == "2027-02-18"
    assert client.post(f"/contratos/{c['id']}/confirmar").status_code == 409
    assert client.post(f"/contratos/{c['id']}/pagamentos", json={"valor": 2500}).get_json()["sinal_quitado"]
    assert client.post(f"/contratos/{c['id']}/confirmar").get_json()["situacao"] == "confirmado"
    assert client.get("/apresentacoes").get_json()[0]["situacao"] == "confirmada"
    assert client.get("/contratos").get_json()[0]["valor_restante"] == 2500.0
    r = client.post(f"/contratos/{c['id']}/cancelar").get_json()
    assert r["valor_retido"] == 0.0 and r["valor_a_devolver"] == 2500.0
    assert client.get("/apresentacoes").get_json()[0]["situacao"] == "cancelada"
