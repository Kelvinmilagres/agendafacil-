"""Entidade Contrato (H05). Valores monetários em reais (Decimal). A situação segue o padrão State."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.dominio.contratacao.estados import EstadoContrato, estado_de


@dataclass
class Contrato:
    apresentacao_id: int
    tipo_evento: str
    contratante: str
    valor_cache: Decimal
    sinal_exigido: Decimal
    prazo_confirmacao: date
    situacao: str = "aguardando_sinal"  # aguardando_sinal | confirmado | cancelado
    id: int | None = None

    @property
    def estado(self) -> EstadoContrato:
        return estado_de(self.situacao)
