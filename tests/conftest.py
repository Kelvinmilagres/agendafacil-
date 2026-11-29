import os

# Os testes existentes chamam a API sem login; os testes de autenticação ligam o login explicitamente.
os.environ.setdefault("AGENDAFACIL_LOGIN", "off")
