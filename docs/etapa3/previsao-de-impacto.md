# Pedido de mudança e previsão de impacto (C03, ADR-004)

> Exemplo preparado para o vídeo. Se o professor ou o cliente passou um pedido de mudança específico, troque o texto abaixo
> e refaça a busca da seção "Evidência".

## Pedido de mudança
O cliente (Douglas Cardoso) pediu que, para **formaturas**, o sinal passe de **30% para 40%** do cachê e o prazo de
confirmação do contrato passe de **15 para 21 dias** antes do evento.

## Previsão de impacto

| O que | Previsão |
|---|---|
| Código de produção a alterar | 1 arquivo: `app/dominio/contratacao/politicas.py`, classe `PoliticaFormatura` (2 linhas: `percentual_sinal` e `dias_prazo_confirmacao`) |
| Arquivos alterados fora do módulo `contratacao` | **0** (rotas, persistência, tela e pagamentos só recebem os valores já calculados) |
| Testes a atualizar | `tests/test_contratacao.py`: sinal de formatura (R$ 5.000 passa de R$ 1.500 para R$ 2.000) e prazo (20/03/2027 passa de 05/03 para 27/02) |
| Esforço estimado | menos de 1 hora (meta do C03: 4 horas) |
| Risco | contratos de formatura já registrados guardam o sinal e o prazo calculados na criação; combinar com o cliente se a nova regra vale para eles |

## Evidência
Onde o tipo "formatura" aparece no código da aplicação:

```
$ grep -rn "formatura" app --include=*.py
app/dominio/contratacao/politicas.py:48:class PoliticaFormatura(_PoliticaPercentual):
app/dominio/contratacao/politicas.py:62:    "formatura": PoliticaFormatura(),
```

Só o módulo `contratacao` conhece as regras de cada tipo de evento (segredo do módulo, ADR-004).
