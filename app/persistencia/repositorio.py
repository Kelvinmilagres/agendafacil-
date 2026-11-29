"""Adaptador de persistência (segredo: banco, mapeamento e transações)."""
from contextlib import contextmanager
from contextvars import ContextVar
from decimal import Decimal
from threading import RLock

from sqlalchemy import (create_engine, Column, Integer, BigInteger, String, Float, DateTime, Date,
                        ForeignKey, select, text)
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool
from app.dominio.apresentacao import Apresentacao
from app.dominio.contratacao.contrato import Contrato
from app.dominio.pagamentos.pagamento import Pagamento

Base = declarative_base()


def _centavos(valor: Decimal) -> int:
    return int((valor * 100).to_integral_value())


def _reais(centavos: int) -> Decimal:
    return (Decimal(centavos) / 100).quantize(Decimal("0.01"))


class ApresentacaoModel(Base):
    __tablename__ = "apresentacoes"
    id = Column(Integer, primary_key=True)
    local = Column(String(200), nullable=False)
    inicio = Column(DateTime, nullable=False)
    fim = Column(DateTime, nullable=False)
    cache = Column(Float, nullable=False)
    situacao = Column(String(20), nullable=False, default="pendente")


class ContratoModel(Base):
    __tablename__ = "contratos"
    id = Column(Integer, primary_key=True)
    apresentacao_id = Column(Integer, ForeignKey("apresentacoes.id"), nullable=False)
    tipo_evento = Column(String(30), nullable=False)
    contratante = Column(String(200), nullable=False)
    valor_cache = Column(BigInteger, nullable=False)
    sinal_exigido = Column(BigInteger, nullable=False)
    prazo_confirmacao = Column(Date, nullable=False)
    situacao = Column(String(20), nullable=False, default="aguardando_sinal")


class PagamentoModel(Base):
    __tablename__ = "pagamentos"
    id = Column(Integer, primary_key=True)
    contrato_id = Column(Integer, ForeignKey("contratos.id"), nullable=False)
    valor = Column(BigInteger, nullable=False)
    data = Column(Date, nullable=False)


class ControleAgendaModel(Base):
    __tablename__ = "controle_agenda"
    id = Column(Integer, primary_key=True)


def _contrato(m: ContratoModel) -> Contrato:
    return Contrato(m.apresentacao_id, m.tipo_evento, m.contratante, _reais(m.valor_cache),
                    _reais(m.sinal_exigido), m.prazo_confirmacao, m.situacao, m.id)


class RepositorioSQL:
    def __init__(self, url: str):
        kwargs = {}
        if url.startswith("sqlite") and ":memory:" in url:
            kwargs = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
        self._engine = create_engine(url, **kwargs)
        self._sqlite = self._engine.dialect.name == "sqlite"
        self._serializador_local = RLock()
        self._sessao_ativa = ContextVar(f"agenda_sessao_{id(self)}", default=None)
        Base.metadata.create_all(self._engine)
        with sessionmaker(bind=self._engine).begin() as s:
            if self._engine.dialect.name in ("mysql", "mariadb"):
                s.execute(mysql_insert(ControleAgendaModel).values(id=1).prefix_with("IGNORE"))
            elif s.get(ControleAgendaModel, 1) is None:
                s.add(ControleAgendaModel(id=1))
        self._Session = sessionmaker(bind=self._engine)

    @contextmanager
    def _sessao(self):
        ativa = self._sessao_ativa.get()
        if ativa is not None:
            yield ativa
        else:
            with self._Session.begin() as s:
                yield s

    @contextmanager
    def transacao_confirmacao(self):
        """Serializa a verificação e a gravação de apresentações confirmadas.

        MySQL: trava uma linha estável com SELECT FOR UPDATE, inclusive quando
        a agenda não tem apresentações. SQLite: usa bloqueio de escrita e um
        lock local para suportar o SQLite em memória nos testes.
        """
        if self._sessao_ativa.get() is not None:
            yield
            return
        with self._serializador_local:
            with self._Session.begin() as s:
                if self._sqlite:
                    s.execute(text("UPDATE controle_agenda SET id = id WHERE id = 1"))
                else:
                    s.execute(select(ControleAgendaModel.id).where(
                        ControleAgendaModel.id == 1).with_for_update()).scalar_one()
                token = self._sessao_ativa.set(s)
                try:
                    yield
                finally:
                    self._sessao_ativa.reset(token)

    def salvar(self, a: Apresentacao) -> Apresentacao:
        with self._sessao() as s:
            m = ApresentacaoModel(local=a.local, inicio=a.inicio, fim=a.fim,
                                  cache=a.cache, situacao=a.situacao)
            s.add(m)
            s.flush()
            a.id = m.id
        return a

    def listar(self) -> list[Apresentacao]:
        with self._sessao() as s:
            return [Apresentacao(m.local, m.inicio, m.fim, m.cache, m.situacao, m.id)
                    for m in s.query(ApresentacaoModel).all()]

    def buscar(self, id: int) -> Apresentacao | None:
        with self._sessao() as s:
            m = s.get(ApresentacaoModel, id)
            if m is None:
                return None
            return Apresentacao(m.local, m.inicio, m.fim, m.cache, m.situacao, m.id)

    def atualizar(self, a: Apresentacao) -> None:
        with self._sessao() as s:
            m = s.get(ApresentacaoModel, a.id)
            m.local, m.inicio, m.fim, m.cache, m.situacao = a.local, a.inicio, a.fim, a.cache, a.situacao

    def excluir(self, id: int) -> None:
        with self._sessao() as s:
            m = s.get(ApresentacaoModel, id)
            if m is not None:
                s.delete(m)

    def tem_contrato(self, apresentacao_id: int) -> bool:
        with self._sessao() as s:
            return s.query(ContratoModel).filter(ContratoModel.apresentacao_id == apresentacao_id).count() > 0

    def salvar_contrato(self, c: Contrato) -> Contrato:
        with self._sessao() as s:
            m = ContratoModel(apresentacao_id=c.apresentacao_id, tipo_evento=c.tipo_evento,
                              contratante=c.contratante, valor_cache=_centavos(c.valor_cache),
                              sinal_exigido=_centavos(c.sinal_exigido),
                              prazo_confirmacao=c.prazo_confirmacao, situacao=c.situacao)
            s.add(m)
            s.flush()
            c.id = m.id
        return c

    def buscar_contrato(self, id: int) -> Contrato | None:
        with self._sessao() as s:
            m = s.get(ContratoModel, id)
            return None if m is None else _contrato(m)

    def listar_contratos(self) -> list[Contrato]:
        with self._sessao() as s:
            return [_contrato(m) for m in s.query(ContratoModel).all()]

    def atualizar_contrato(self, c: Contrato) -> None:
        with self._sessao() as s:
            m = s.get(ContratoModel, c.id)
            m.situacao = c.situacao

    def salvar_pagamento(self, p: Pagamento) -> Pagamento:
        with self._sessao() as s:
            m = PagamentoModel(contrato_id=p.contrato_id, valor=_centavos(p.valor), data=p.data)
            s.add(m)
            s.flush()
            p.id = m.id
        return p

    def listar_pagamentos(self, contrato_id: int) -> list[Pagamento]:
        with self._sessao() as s:
            ms = (s.query(PagamentoModel).filter(PagamentoModel.contrato_id == contrato_id)
                  .order_by(PagamentoModel.id).all())
            return [Pagamento(m.contrato_id, _reais(m.valor), m.data, m.id) for m in ms]
