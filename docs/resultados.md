# Resultados

Resumo dos principais números do projeto. Os detalhes de cada etapa estão em [metodologia.md](metodologia.md), as tabelas completas em `resultados/tabelas/` e as figuras em `docs/figuras/`. Unidades: Mt por ano (CH₄ e N₂O em CO₂ equivalente, GWP AR5).

## 1. Modelo escolhido

A regressão linear (tendência + mês, com cenários de janela e interação) foi escolhida por validação cruzada em cada série:

| Série | Experimento | Configuração | MAPE validação | MAPE teste 2019–2024 |
|---|---|---|---|---|
| CO₂ fóssil | RL-10 | tendência recente, 15 anos, com interação | 6,0% | 19,7% |
| CO₂ de biomassa | RL-15 | tendência recente, 5 anos, com interação | 8,2% | 8,6% |
| CH₄ | RL-24 | tendência de longo prazo, com interação | 2,4% | 2,4% |
| N₂O | RL-39 | tendência recente, 10 anos | 2,1% | 4,3% |

Acrescentar a origem da emissão como variável (com SelectKBest ou RFE) não melhorou a validação em nenhuma série.

## 2. Comparação entre algoritmos

![Métricas](figuras/comparacao_1_metricas.png)

A regressão linear tem o menor erro em CH₄, N₂O e CO₂ de biomassa (Wilcoxon com correção de Holm, 5%). No CO₂ fóssil, a árvore e o XGBoost erram menos no teste porque repetem o último patamar, e as emissões de fato ficaram estáveis em 2019–2024. Mas árvores **não extrapolam**: empurrar o tempo dez anos para frente não muda a previsão. Por isso a regressão linear é o modelo recomendado para projetar 2030.

## 3. Projeção para 2030

![Projeção anual](figuras/projecao_anual.png)

| Série | 2024 | 2030 central | Variação | Faixa entre cenários |
|---|---|---|---|---|
| CO₂ fóssil | 491,5 | 482,4 | −1,8% | 481 a 578 |
| CO₂ de biomassa | 1.003,1 | 1.206,3 | +20,3% | 908 a 1.206 |
| CH₄ | 619,0 | 679,9 | +9,8% | 608 a 680 |
| N₂O | 169,1 | 188,9 | +11,7% | 162 a 189 |

No escopo comparável à NDC (CO₂ fóssil + CH₄ + N₂O, sem uso da terra), as emissões vão de 994 Mt em 2005 e 1.280 Mt em 2024 para **1.351 Mt em 2030** (faixa de 1.251 a 1.446 Mt). A meta da NDC (1,20 GtCO₂e) é líquida e inclui uso da terra, então a comparação é só de ordem de grandeza (`resultados/tabelas/ndc_comparacao.csv`).

## 4. Vigilância setorial

![Matriz](figuras/vigilancia_1_matriz.png)

- Em 2024, três setores somam 60% do escopo: gado (35%), transporte rodoviário (16%) e fertilizantes (9%).
- O conjunto deve crescer 3,8% até 2030. Setores que crescem pelo menos o dobro disso (7,6%) e pelo menos 1 Mt entram em alerta: **calagem (+34%), ureia (+29%), N₂O indireto de solos (+17%), esgoto (+14%), aterros (+12%)**, além de fertilizantes (+13%) e gado (+8%) entre os grandes.
- **Teste retrospectivo** (modelo ajustado até 2018): dos 6 setores que mais cresceram até 2024, o modelo apontou 5; acertou a direção em 78% dos setores; o alarme falso foi a geração de eletricidade (crise hídrica de 2014–2015).

![Teste retrospectivo](figuras/vigilancia_4_teste_retrospectivo.png)

**Proposta ao MMA:** um serviço de vigilância contínua que reajusta o modelo a cada nova base de dados e sinaliza os setores que estão acelerando.

## Pendências

- Testes de hipóteses HAC/Newey-West usados na apresentação (a incluir em `src/avaliacao/estatistica.py`).
- Gráfico de comparação com a NDC.
