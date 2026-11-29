"""Camada web (segredo: formato HTTP/JSON). Só chama os serviços do domínio."""
from datetime import datetime
from decimal import Decimal, InvalidOperation
from flask import Blueprint, jsonify, request
from app.dominio.apresentacao import Apresentacao
from app.dominio.contratacao.contrato import Contrato
from app.dominio.contratacao.politicas import TIPOS_EVENTO
from app.dominio.contratacao.servico import ServicoContratos
from app.dominio.pagamentos.pagamento import SaldoContrato
from app.dominio.pagamentos.servico import ServicoPagamentos
from app.dominio.servico import ServicoAgenda, ErroDominio, NaoEncontrado
from app.web.auth import registrar_auth


def _corpo() -> dict:
    d = request.get_json(force=True)
    if not isinstance(d, dict):
        raise ValueError("corpo deve ser um objeto JSON")
    return d


def _dinheiro(v) -> Decimal:
    if isinstance(v, bool):
        raise ValueError("valor inválido")
    try:
        return Decimal(str(v))
    except InvalidOperation:
        raise ValueError("valor inválido") from None


def _apresentacao_json(a: Apresentacao) -> dict:
    return {"id": a.id, "local": a.local, "inicio": a.inicio.isoformat(),
            "fim": a.fim.isoformat(), "cache": a.cache, "situacao": a.situacao}


def _saldo_json(s: SaldoContrato) -> dict:
    return {"valor_cache": float(s.valor_cache), "total_pago": float(s.total_pago),
            "valor_restante": float(s.valor_restante), "sinal_exigido": float(s.sinal_exigido),
            "sinal_quitado": s.sinal_quitado, "quitado": s.quitado}


def _contrato_json(c: Contrato, s: SaldoContrato) -> dict:
    return {"id": c.id, "apresentacao_id": c.apresentacao_id, "tipo_evento": c.tipo_evento,
            "contratante": c.contratante, "situacao": c.situacao,
            "prazo_confirmacao": c.prazo_confirmacao.isoformat(), **_saldo_json(s)}


def criar_blueprint(agenda: ServicoAgenda, contratos: ServicoContratos,
                    pagamentos: ServicoPagamentos, exigir_login: bool = False) -> Blueprint:
    bp = Blueprint("agenda", __name__, static_folder="static", static_url_path="/static")
    registrar_auth(bp, exigir_login)

    @bp.errorhandler(NaoEncontrado)
    def nao_encontrado(e):
        return jsonify(erro=str(e)), 404

    @bp.errorhandler(ErroDominio)
    def erro_dominio(e):
        return jsonify(erro=str(e)), 409

    @bp.get("/")
    def tela():
        return bp.send_static_file("index.html")

    @bp.get("/saude")
    def saude():
        return jsonify(status="ok")

    @bp.get("/tipos-evento")
    def tipos_evento():
        return jsonify(list(TIPOS_EVENTO))

    @bp.post("/apresentacoes")
    def cadastrar():
        try:
            d = _corpo()
            a = Apresentacao(d["local"], datetime.fromisoformat(d["inicio"]),
                             datetime.fromisoformat(d["fim"]), float(d["cache"]),
                             d.get("situacao", "pendente"))
        except (KeyError, ValueError, TypeError):
            return jsonify(erro="Requisição inválida."), 400
        salvo = agenda.cadastrar(a)
        return jsonify(id=salvo.id), 201

    @bp.put("/apresentacoes/<int:id>")
    def editar(id: int):
        try:
            d = _corpo()
            nova = Apresentacao(d["local"], datetime.fromisoformat(d["inicio"]),
                                datetime.fromisoformat(d["fim"]), float(d["cache"]), d.get("situacao", "pendente"))
        except (KeyError, ValueError, TypeError):
            return jsonify(erro="Requisição inválida."), 400
        return jsonify(_apresentacao_json(agenda.atualizar(id, nova)))

    @bp.delete("/apresentacoes/<int:id>")
    def excluir(id: int):
        agenda.excluir(id)
        return "", 204

    @bp.get("/apresentacoes")
    def listar():
        return jsonify([_apresentacao_json(a) for a in agenda.listar()])

    @bp.post("/contratos")
    def registrar_contrato():
        try:
            d = _corpo()
            apresentacao_id, tipo, contratante = int(d["apresentacao_id"]), str(d["tipo_evento"]), str(d["contratante"])
        except (KeyError, ValueError, TypeError):
            return jsonify(erro="Requisição inválida."), 400
        c = contratos.registrar(apresentacao_id, tipo, contratante)
        return jsonify(_contrato_json(c, pagamentos.saldo(c.id))), 201

    @bp.get("/contratos")
    def listar_contratos():
        return jsonify([_contrato_json(c, pagamentos.saldo(c.id)) for c in contratos.listar()])

    @bp.post("/contratos/<int:id>/pagamentos")
    def registrar_pagamento(id: int):
        try:
            valor = _dinheiro(_corpo()["valor"])
        except (KeyError, ValueError, TypeError):
            return jsonify(erro="Requisição inválida."), 400
        return jsonify(_saldo_json(pagamentos.registrar(id, valor))), 201

    @bp.get("/contratos/<int:id>/saldo")
    def saldo(id: int):
        return jsonify(_saldo_json(pagamentos.saldo(id)))

    @bp.post("/contratos/<int:id>/confirmar")
    def confirmar(id: int):
        c = contratos.confirmar(id)
        return jsonify(_contrato_json(c, pagamentos.saldo(c.id)))

    @bp.post("/contratos/<int:id>/cancelar")
    def cancelar(id: int):
        r = contratos.cancelar(id)
        return jsonify(contrato=_contrato_json(r.contrato, pagamentos.saldo(id)),
                       total_pago=float(r.total_pago), valor_retido=float(r.valor_retido),
                       valor_a_devolver=float(r.valor_a_devolver))

    return bp
