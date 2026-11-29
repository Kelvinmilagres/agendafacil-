"""Verificação de concorrência e atomicidade nas confirmações da agenda."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from decimal import Decimal
from threading import Barrier

import pytest

from app.dominio.apresentacao import Apresentacao
from app.dominio.contratacao.servico import ServicoContratos
from app.dominio.pagamentos.servico import ServicoPagamentos
from app.dominio.servico import ErroDominio, ServicoAgenda
from app.persistencia.repositorio import RepositorioSQL


def servicos(url):
    repo = RepositorioSQL(url)
    agenda = ServicoAgenda(repo)
    pagamentos = ServicoPagamentos(repo, lambda: date(2027, 2, 1))
    contratos = ServicoContratos(repo, agenda, pagamentos, lambda: date(2027, 2, 1))
    return repo, agenda, pagamentos, contratos


def preparar(agenda, pagamentos, contratos, inicio, fim):
    show = agenda.cadastrar(Apresentacao("Salão Fictício", inicio, fim, 5000.0))
    contrato = contratos.registrar(show.id, "casamento", "Contratante Fictício")
    pagamentos.registrar(contrato.id, Decimal("2500.00"))
    return show.id, contrato.id


def executar_confirmacoes_concorrentes(url):
    repo1, agenda1, pagamentos1, contratos1 = servicos(url)
    repo2, agenda2, pagamentos2, contratos2 = servicos(url)
    inicio = datetime(2027, 3, 20, 20)
    _, id1 = preparar(agenda1, pagamentos1, contratos1, inicio, inicio + timedelta(hours=2))
    _, id2 = preparar(agenda2, pagamentos2, contratos2, inicio + timedelta(hours=1),
                     inicio + timedelta(hours=3))
    inicio_conjunto = Barrier(2)

    def confirmar(contratos, id):
        inicio_conjunto.wait(timeout=10)
        try:
            contratos.confirmar(id)
            return "confirmado"
        except ErroDominio:
            return "bloqueado"

    with ThreadPoolExecutor(max_workers=2) as executor:
        a = executor.submit(confirmar, contratos1, id1)
        b = executor.submit(confirmar, contratos2, id2)
        resultados = [a.result(timeout=20), b.result(timeout=20)]

    assert sorted(resultados) == ["bloqueado", "confirmado"]
    assert sum(x.situacao == "confirmada" for x in agenda1.listar()) == 1
    assert sum(x.situacao == "confirmado" for x in contratos1.listar()) == 1
    return repo1, repo2


def test_confirmacoes_simultaneas_sqlite(tmp_path):
    url = f"sqlite:///{tmp_path / 'conflitos.db'}"
    executar_confirmacoes_concorrentes(url)


def test_confirmacao_e_gravacao_contratual_sao_atomicas(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'rollback.db'}"
    repo, agenda, pagamentos, contratos = servicos(url)
    apresentacao_id, contrato_id = preparar(
        agenda, pagamentos, contratos,
        datetime(2027, 3, 20, 20), datetime(2027, 3, 20, 22),
    )

    def falhar(_):
        raise RuntimeError("Falha simulada na gravação do contrato")

    monkeypatch.setattr(repo, "atualizar_contrato", falhar)
    with pytest.raises(RuntimeError, match="Falha simulada"):
        contratos.confirmar(contrato_id)
    assert agenda.obter(apresentacao_id).situacao == "pendente"
    assert contratos.obter(contrato_id).situacao == "aguardando_sinal"
