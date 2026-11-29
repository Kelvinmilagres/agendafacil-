# Roteiro do vídeo da Etapa 3 (alvo: 4min35, limite: 5min)

Captura de tela com narração, sem edição. Divisão pelas histórias de cada um (Etapa 2):
**Kelvin** (H01/H02, pipeline e PR), **Laura** (H03 e H04) e **Diego** (H05/H06 e pedido de mudança).

## 1. Antes de gravar
1. **Local, tudo verde:** `pip install -r requirements.txt` e `pytest --cov=app --cov-branch`.
2. **Copie só os arquivos novos ou alterados** para o seu clone (veja a lista no fim). Não sobrescreva
   `tests/test_conflitos.py` nem `tests/test_arquitetura.py` com versões antigas.
3. **Montar o PR** (a `main` recebe tudo, menos o arquivo do PR):
   ```
   git checkout main
   git add -A
   git reset -q tests/test_conflitos_c02.py
   git commit -m "feat: incremento 1 (contratos, pagamentos, State, tela)"
   git push origin main

   git checkout -b test/c02-casos-limite
   git add tests/test_conflitos_c02.py
   git commit -m "test: 10 casos de conflito de horário (C02) por partição e valor-limite"
   git push -u origin test/c02-casos-limite
   ```
   Abra o PR (descrição pelo modelo, checklist do Template 18). **Autor e revisor precisam ser pessoas diferentes:**
   peça a Laura ou a Diego para revisar e aprovar. Espere o pipeline terminar antes de gravar; deixe abertas as abas *Checks* e *Summary*.
4. Depois do merge e da gravação: `git checkout main && git pull && git tag incremento-1 && git push origin incremento-1`
   (a tag é entrega E3-2).
5. **Login:** usuário `douglas`, senha `samba2026` (entre antes de gravar, ou grave a tela de login em 5 segundos).
6. **Servidor:** `rm -f agendafacil.db && flask --app app run`; abra http://127.0.0.1:5000, zoom 125%.
7. **Janelas prontas:** sistema, aba do PR, `docs/etapa3/previsao-de-impacto.md`, terminal na pasta do projeto.
8. **Entrega:** vídeo não listado, acesso liberado ao professor; o link vai no documento da Etapa 3.

## 2. Linha do tempo

| Tempo | Quem | Tela |
|---|---|---|
| 0:00 a 0:15 | Kelvin | Sistema (abertura) |
| 0:15 a 0:45 | Kelvin | H01/H02: exemplo A, cadastrar, ver a agenda |
| 0:45 a 1:15 | Laura | H03: exemplo B (recusado), exemplo C (aceito no limite) |
| 1:15 a 2:10 | Diego | H05/H06: exemplo D, registrar contrato, pagamentos |
| 2:10 a 2:45 | Laura | H04: situação do contrato, confirmar, cancelar |
| 2:45 a 3:35 | Kelvin | GitHub: PR, checklist, pipeline (build, testes, cobertura) |
| 3:35 a 4:30 | Diego | `previsao-de-impacto.md` e `grep` no terminal |
| 4:30 a 4:35 | Kelvin | Encerramento |

## 3. Falas sugeridas (adapte)

**Kelvin, abertura + H01/H02** (exemplo **A**, *Cadastrar apresentação*)
"Olá, professor. Somos o grupo G05: Diego, Kelvin e Laura. Este é o incremento 1 do AgendaFácil, da banda 6 do Samba. Eu cuido da agenda: cadastro um show confirmado no Clube Vila Rica, dia 20 de março, das 20h às 22h, cachê de cinco mil reais. Ele aparece na agenda, ordenado por data, com a situação."

**Laura, H03** (exemplo **B**, *Cadastrar*; depois exemplo **C**, *Cadastrar*)
"Eu cuido da regra de conflito de horários. Tento cadastrar outro show confirmado das 21h às 23h, e o sistema recusa: conflito com um show confirmado. Agora o caso limite: este começa às 22h, quando o primeiro termina. Não é conflito, e o sistema aceita."

**Diego, H05/H06** (exemplo **D**, *Cadastrar*; em Contratos: *casamento*, "Família Silva", *Registrar contrato*; pagar 2000; pagar 1000; pagar 5000)
"Eu cuido dos contratos e dos pagamentos. Este casamento está pendente. Registro o contrato: a política do tipo casamento calcula o sinal de três mil reais, metade do cachê, e o prazo de confirmação, 11 de março. Pago dois mil, e o restante do cachê cai para quatro mil. Pago mais mil, e o sinal fecha. Um pagamento de cinco mil é recusado, porque excede o restante."

**Laura, H04** (nos botões do contrato: *Confirmar contrato*; depois *Cancelar contrato*)
"Eu cuido do acompanhamento das contratações. O contrato está aguardando confirmação. Com o sinal pago, confirmo: o contrato fica confirmado e a apresentação passa a confirmada na agenda. Cancelando, o sistema informa quanto do sinal é retido ou devolvido, e as ações deixam de aparecer. Cada situação define as transições válidas: é o padrão State."

**Kelvin, pull request** (GitHub: PR, *Checks*, *Summary*)
"Agora o pull request. Ele traz os dez casos de teste do C02, por partição e valor-limite. A descrição segue o checklist de revisão e foi revisado por outro integrante. O pipeline roda sozinho: o build instala as dependências e compila, os testes passam e a cobertura de comandos e de ramos aparece no resumo. Com o pipeline verde, o PR entra na main."

**Diego, pedido de mudança** (`previsao-de-impacto.md`; terminal: `grep -rn "formatura" app --include=*.py`)
"Por fim, o pedido de mudança: para formaturas, o sinal passa de 30 para 40% e o prazo de confirmação, de 15 para 21 dias. Como as regras ficam atrás da interface PoliticaContratacao, com uma classe por tipo de evento, a mudança fica na classe PoliticaFormatura, em duas linhas. A busca mostra que formatura só aparece nesse arquivo: zero arquivos alterados fora do módulo de contratação. Estimamos menos de uma hora, dentro da meta de quatro. O risco a combinar com o cliente: contratos já registrados mantêm o sinal calculado na época."

**Kelvin, encerramento**
"Esse foi o incremento 1. Arquitetura, pirâmide de testes e casos por valor-limite estão no documento da Etapa 3. Obrigado!"

## 4. Se algo der errado
- **Passou de 4:50 no ensaio:** corte a frase de abertura do Kelvin e a do risco do Diego.
- **"Requisição inválida":** campo vazio; preencha e tente de novo.
- **Dados bagunçados:** pare o servidor, `rm -f agendafacil.db` e suba de novo.
- **Datas:** os exemplos estão em 2027 de propósito (prazo de casamento é 30 dias antes do evento).

## 5. Valores provisórios
Sinal, prazo e retenção por tipo de evento (`app/dominio/contratacao/politicas.py`) são provisórios
(casamento 50%, 30 dias; formatura 30%, 15 dias; outro 40%, 7 dias). Se RN02 a RN04 dizem outra coisa, ajuste lá e em
`tests/test_contratacao.py`, e refaça os números das falas (3.000 e 11 de março).

## 6. Arquivos novos ou alterados
Novos: `app/dominio/contratacao/{contrato,estados,politicas,servico}.py`, `app/dominio/pagamentos/{calculo,pagamento,servico}.py`,
`app/web/static/{index.html,extras.js,extras.css}`, `app/web/auth.py`, `docs/etapa3/*`, `tests/{conftest,test_edicao_login,dobles,test_agenda_servico,test_api,test_arquitetura_modulos,test_conflitos_c02,test_contratacao,test_estados,test_pagamentos}.py`.
Alterados: `app/__init__.py`, `app/dominio/servico.py`, `app/persistencia/repositorio.py`, `app/web/rotas.py`,
`app/dominio/{contratacao,pagamentos}/__init__.py`, `tests/test_fluxo_minimo.py` (1 teste novo no fim), `.github/workflows/ci.yml`, `README.md`.
