# LEIAME — AgendaFácil

**SISTEMA:** AgendaFácil — sistema de agenda, contratações e pagamentos de apresentações musicais.

**CLIENTE:** Banda 6 do Samba. Representante/contato registrado no projeto: Douglas Cardoso.

**EQUIPE:** Diego Henrique Marques Magalhães, Kelvin Fernando Milagres de Castro e Laura Andrade Pires.

**DISCIPLINA:** CSI410 — Engenharia de Software II — 2026/2.

---

## ACESSO E INSTALAÇÃO

**Repositório:** https://github.com/Kelvinmilagres/agendafacil-

**Release:** v1.0 — https://github.com/Kelvinmilagres/agendafacil-/releases/tag/v1.0

**Sistema implantado:** não há URL de implantação externa registrada. A execução é local.

**Comando único para iniciar, após a instalação:**

```bash
flask --app app run
```

Depois de iniciar, acesse http://127.0.0.1:5000 no navegador.

### Requisitos de software e hardware

- Python 3.12 (versão utilizada no pipeline do projeto).
- Git, para clonar o repositório.
- Navegador web atualizado.
- Computador capaz de executar Python 3.12 e instalar as dependências do projeto.
- Não foi definida uma configuração mínima específica de processador, memória ou armazenamento.

### Passo a passo

1. Clone o repositório e entre na pasta do projeto:

   ```bash
   git clone https://github.com/Kelvinmilagres/agendafacil-.git
   cd agendafacil-
   ```

2. Crie um ambiente virtual:

   ```bash
   python -m venv .venv
   ```

3. Ative o ambiente virtual.

   **Windows (Prompt de Comando):**

   ```bat
   .venv\Scripts\activate.bat
   ```

   **Windows (PowerShell):**

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   **Linux/macOS:**

   ```bash
   source .venv/bin/activate
   ```

4. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

5. Inicie a aplicação:

   ```bash
   flask --app app run
   ```

6. Abra http://127.0.0.1:5000 no navegador.

### Banco de dados

Por padrão, a aplicação utiliza SQLite local e cria as tabelas automaticamente no primeiro início. O arquivo do banco é `agendafacil.db`.

Para utilizar MySQL, configure a variável de ambiente `DATABASE_URL` com uma URL de conexão válida. Exemplo:

```text
mysql+pymysql://usuario:senha@localhost/agendafacil
```

O MySQL não é necessário para a execução local padrão com SQLite.

### Login de demonstração

O login é exigido por padrão. Quando as variáveis de ambiente não são configuradas, as credenciais demonstrativas definidas no código são:

- **Usuário:** `douglas`
- **Senha:** `samba2026`

Essas credenciais são apenas para demonstração acadêmica. Para definir outras credenciais, configure `AGENDAFACIL_USUARIO` e `AGENDAFACIL_SENHA` no ambiente antes de iniciar a aplicação. A chave de sessão pode ser configurada por `AGENDAFACIL_SECRET`.

---

## COMO EXECUTAR OS TESTES

Na raiz do repositório, com o ambiente virtual ativado e as dependências instaladas, execute:

```bash
pytest --cov=app --cov-branch --cov-report=term-missing
```

Esse comando executa a suíte automatizada e apresenta a cobertura de comandos e de ramos.

**Pipeline (GitHub Actions):** https://github.com/Kelvinmilagres/agendafacil-/actions

O pipeline utiliza Python 3.12, instala as dependências, compila a aplicação e executa os testes com cobertura. Também configura um serviço MySQL 8.0 para o teste de integração de concorrência. Para executar esse teste MySQL localmente, configure `MYSQL_TEST_URL` apontando para um banco exclusivo de testes com nome iniciado por `agendafacil_test`. Sem essa variável, o teste MySQL é ignorado; os demais testes continuam sendo executados.

---

## COMO TESTAR O SISTEMA

### Histórias implementadas

- **H01 — Cadastro de apresentações:** cadastrar uma apresentação informando local, início, fim, cachê e situação.
- **H02 — Consulta da agenda de shows:** consultar as apresentações cadastradas na lista e no calendário.
- **H03 — Verificação de conflitos de horários:** impedir a confirmação de apresentações com horários sobrepostos.
- **H04 — Acompanhamento das contratações:** acompanhar a situação dos contratos e realizar confirmação ou cancelamento, respeitando as regras do domínio.
- **H05 — Registro de informações contratuais:** registrar contrato, tipo de evento e contratante, calculando o sinal e o prazo de confirmação conforme a política do evento.
- **H06 — Controle dos pagamentos de cachês:** registrar pagamentos e consultar total pago, valor restante e quitação do sinal.

### Mudança implementada

**M04 — Alteração da política de contratação para formaturas:** o sinal exigido passou de 30% para 40% do cachê e o prazo de confirmação passou de 15 para 21 dias antes do evento. O prazo de cancelamento sem retenção permaneceu em 15 dias.

### Roteiro sugerido para o avaliador

1. Entre na aplicação com as credenciais de demonstração ou com as credenciais configuradas pelo grupo.
2. Em **Agenda de apresentações**, cadastre uma apresentação com local fictício, data e horários futuros, cachê e situação. Confira se ela aparece na lista e no calendário (H01 e H02).
3. Cadastre outra apresentação confirmada com horário sobreposto à primeira e confira se o sistema bloqueia o conflito (H03). Também é possível testar horários adjacentes, em que o fim de uma apresentação coincide com o início de outra.
4. Na seção **Contratos e pagamentos**, selecione uma apresentação, escolha o tipo de evento e informe um contratante fictício. Registre o contrato e confira a situação e o prazo de confirmação (H04 e H05).
5. Para verificar a M04, registre um contrato do tipo **formatura** com cachê de R$ 5.000,00. Confira o sinal exigido de R$ 2.000,00 (40%) e o prazo de confirmação calculado para 21 dias antes do evento.
6. No contrato, registre um pagamento e confira o total pago, o valor restante e a situação do sinal (H06).
7. Com o sinal quitado e dentro do prazo, teste a confirmação do contrato. Também é possível testar o cancelamento e conferir os valores retidos e a devolver (H04).

### Dados fictícios disponíveis

A aplicação não depende de registros reais nem de uma base de demonstração previamente populada. O avaliador deve cadastrar dados fictícios durante o roteiro: locais, contratantes, apresentações, datas e valores de cachê. Para o teste da M04, pode ser utilizado o exemplo de cachê de R$ 5.000,00.

---

## LIMITAÇÕES CONHECIDAS

- O AgendaFácil é um protótipo acadêmico; não é destinado à operação em produção nem possui garantia de manutenção posterior.
- A versão documentada é executada localmente; não há URL de implantação externa registrada.
- A utilização de MySQL depende de uma instância instalada e de configuração da variável `DATABASE_URL`. SQLite é o banco padrão para execução local.
- As credenciais demonstrativas padrão são públicas no código e devem ser substituídas por credenciais próprias em qualquer ambiente diferente da demonstração acadêmica.

---

## CONTATO

- **Diego Henrique Marques Magalhães:** [diego.magalhaes@aluno.ufop.edu.br]
- **Kelvin Fernando Milagres de Castro:** [kelvin.castro@aluno.ufop.edu.br]
- **Laura Andrade Pires:** [laura.ap@aluno.ufop.edu.br]
