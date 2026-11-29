# AgendaFácil (CSI410 - UFOP/ICEA)
Sistema de agenda, contratações e pagamentos para a banda "6 do Samba". Protótipo acadêmico com dados fictícios.

Equipe: Diego Henrique Marques Magalhães, Kelvin Fernando Milagres de Castro, Laura Andrade Pires.

## Como executar
```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
flask --app app run            # SQLite local; tela em http://127.0.0.1:5000
DATABASE_URL="mysql+pymysql://user:senha@localhost/agendafacil" flask --app app run   # MySQL
```
## Login
A API exige login (sessão). Padrão de demonstração: usuário `douglas`, senha `samba2026`. Para trocar, defina `AGENDAFACIL_USUARIO`, `AGENDAFACIL_SENHA` e `AGENDAFACIL_SECRET`; `AGENDAFACIL_LOGIN=off` desliga o login (os testes usam isso).

## Testes
```
pytest --cov=app --cov-branch
```
O pipeline (GitHub Actions) roda build, testes e cobertura a cada push em `main` e a cada pull request.
O pipeline inicia um MySQL exclusivo para testes de integração, incluindo duas confirmações concorrentes.
Para executar esse teste localmente, crie um banco descartável com nome iniciado por `agendafacil_test`
e configure `MYSQL_TEST_URL`; o teste recria as tabelas desse banco. Nunca utilize dados reais.
Os horários de apresentação são locais, sem informação de fuso (`YYYY-MM-DDTHH:MM:SS`).
O controle transacional de confirmação usa um registro de bloqueio único no MySQL; por isso,
confirmações são serializadas. Esta escolha deve ser revisada pelo grupo em seus ADRs.

## Estrutura (espelha a visão de módulos)
- `app/dominio`: regras de negócio (sem Flask nem banco)
  - `conflitos.py`: RN01, conflito de horários
  - `contratacao/`: contratos e políticas por tipo de evento (Strategy, ADR-004)
  - `pagamentos/`: pagamentos e valor restante do cachê (RN05)
- `app/persistencia`: adaptador de banco (SQLAlchemy; MySQL ou SQLite)
- `app/web`: rotas HTTP/JSON e a tela (`static/index.html`)
- `docs/adr`: registros de decisão
- `docs/etapa3`: roteiro do vídeo e previsão de impacto

## API
| Método e caminho | Função |
|---|---|
| `POST /apresentacoes`, `GET /apresentacoes` | cadastrar e listar a agenda (bloqueia conflito, RN01) |
| `PUT` e `DELETE /apresentacoes/<id>` | editar e excluir (não vale para apresentação com contrato) |
| `POST /login`, `POST /logout`, `GET /sessao` | login por sessão |
| `GET /tipos-evento` | tipos de evento com política de contratação |
| `POST /contratos`, `GET /contratos` | registrar contrato (calcula sinal e prazo) e listar com saldo |
| `POST /contratos/<id>/pagamentos` | registrar pagamento (`{"valor": 1000}`) |
| `GET /contratos/<id>/saldo` | cachê, pago, restante e situação do sinal |
| `POST /contratos/<id>/confirmar` | confirma se o sinal está pago, no prazo e sem conflito de agenda |
| `POST /contratos/<id>/cancelar` | cancela e informa quanto do sinal é retido ou devolvido |
