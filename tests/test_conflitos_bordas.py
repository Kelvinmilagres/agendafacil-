"""Casos adicionais apontados na revisão: virada de dia e horário local."""
from datetime import datetime, timedelta, timezone

import pytest

from app.dominio.apresentacao import Apresentacao
from app.dominio.conflitos import ha_conflito
from app.dominio.servico import ErroDominio, ServicoAgenda
from tests.dobles import RepositorioMemoria


def test_apresentacoes_consecutivas_na_virada_de_dia_nao_conflitam():
    existente = Apresentacao("A", datetime(2027, 3, 20, 23), datetime(2027, 3, 21, 1), 100, "confirmada")
    nova = Apresentacao("B", datetime(2027, 3, 21, 1), datetime(2027, 3, 21, 3), 100, "confirmada")
    assert not ha_conflito(nova, [existente])


def test_apresentacoes_sobrepostas_na_virada_de_dia_conflitam():
    existente = Apresentacao("A", datetime(2027, 3, 20, 23), datetime(2027, 3, 21, 1), 100, "confirmada")
    nova = Apresentacao("B", datetime(2027, 3, 21, 0, 59), datetime(2027, 3, 21, 2), 100, "confirmada")
    assert ha_conflito(nova, [existente])


def test_nao_mistura_horario_com_fuso_e_horario_local():
    agenda = ServicoAgenda(RepositorioMemoria())
    inicio = datetime(2027, 3, 20, 20, tzinfo=timezone(timedelta(hours=-3)))
    with pytest.raises(ErroDominio, match="inválidos"):
        agenda.cadastrar(Apresentacao("A", inicio, inicio + timedelta(hours=2), 100))
