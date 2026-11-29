"""C02 (confiabilidade): os 10 casos de conflito de horário (RN01), por partição e valor-limite.

Show já confirmado: 20:00 às 22:00. Intervalos semiabertos [início, fim).
"""
from datetime import datetime, timedelta
import pytest
from app.dominio.apresentacao import Apresentacao
from app.dominio.conflitos import ha_conflito

DIA = datetime(2026, 12, 5)


def show(inicio_min: int, fim_min: int, situacao: str = "confirmada") -> Apresentacao:
    """Horários em minutos desde 00:00 (ex.: 20:00 = 1200)."""
    return Apresentacao("Local", DIA + timedelta(minutes=inicio_min),
                        DIA + timedelta(minutes=fim_min), 1000, situacao)


EXISTENTE = show(20 * 60, 22 * 60)

CASOS = [
    # (id do caso, início, fim, há conflito?)
    ("C02-01 totalmente antes", 17 * 60, 19 * 60, False),
    ("C02-02 termina quando o existente começa (limite)", 18 * 60, 20 * 60, False),
    ("C02-03 termina 1 min depois do início (limite)", 18 * 60, 20 * 60 + 1, True),
    ("C02-04 sobreposição parcial no início", 19 * 60, 21 * 60, True),
    ("C02-05 contido no existente", 20 * 60 + 30, 21 * 60 + 30, True),
    ("C02-06 contém o existente", 19 * 60, 23 * 60, True),
    ("C02-07 mesmo intervalo", 20 * 60, 22 * 60, True),
    ("C02-08 sobreposição parcial no fim", 21 * 60, 23 * 60, True),
    ("C02-09 começa quando o existente termina (limite)", 22 * 60, 24 * 60, False),
    ("C02-10 começa 1 min antes do término (limite)", 21 * 60 + 59, 23 * 60, True),
]


@pytest.mark.parametrize("inicio,fim,esperado", [c[1:] for c in CASOS], ids=[c[0] for c in CASOS])
def test_dez_casos_de_conflito(inicio, fim, esperado):
    assert ha_conflito(show(inicio, fim), [EXISTENTE]) is esperado


def test_show_pendente_nao_bloqueia():
    assert not ha_conflito(show(20 * 60, 22 * 60), [show(20 * 60, 22 * 60, "pendente")])


def test_sem_shows_existentes_nao_ha_conflito():
    assert not ha_conflito(show(20 * 60, 22 * 60), [])
