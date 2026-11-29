"""Login por sessão (camada web). Usuário e senha vêm do ambiente; o padrão serve só para demonstração."""
import hmac
import os
from flask import jsonify, request, session

PUBLICAS = {"agenda.tela", "agenda.static", "agenda.login", "agenda.sessao", "agenda.saude", "agenda.tipos_evento"}


def registrar_auth(bp, exigir_login: bool) -> None:
    usuario = os.environ.get("AGENDAFACIL_USUARIO", "douglas")
    senha = os.environ.get("AGENDAFACIL_SENHA", "samba2026")

    @bp.before_request
    def proteger():
        if exigir_login and request.endpoint not in PUBLICAS and not session.get("usuario"):
            return jsonify(erro="Faça login para continuar."), 401

    @bp.post("/login")
    def login():
        d = request.get_json(silent=True)
        d = d if isinstance(d, dict) else {}
        ok = (hmac.compare_digest(str(d.get("usuario", "")).encode(), usuario.encode())
              and hmac.compare_digest(str(d.get("senha", "")).encode(), senha.encode()))
        if not ok:
            return jsonify(erro="Usuário ou senha incorretos."), 401
        session["usuario"] = usuario
        return jsonify(usuario=usuario)

    @bp.post("/logout")
    def logout():
        session.clear()
        return jsonify(ok=True)

    @bp.get("/sessao")
    def sessao():
        logado = bool(session.get("usuario"))
        return jsonify(login_ativo=exigir_login, autenticado=logado or not exigir_login, usuario=session.get("usuario"))
