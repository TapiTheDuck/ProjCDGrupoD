# Metodologia

Este documento reúne as explicações dos notebooks do projeto, na mesma ordem do código em `src/`. O código traz só comentários curtos; as justificativas ficam aqui.

## 1. Tratamento dos dados (`src/dados/tratamento.py`)

### Origem e recorte
As planilhas mensais do EDGAR 2025 (aba *IPCC 2006*) trazem as emissões de todos os países, por categoria IPCC e por ano, com uma coluna para cada mês. O tratamento mantém só o Brasil (`Country_code_A3 = BRA`) e remove as colunas que ficam constantes depois desse filtro (`IPCC_annex`, `C_group_IM24_sh`, `Country_code_A3`, `Name`).

### Perfilamento
Antes de qualquer transformação, o código confere que não há valores ausentes nos meses, emissões negativas nem séries com anos repetidos. Nas planilhas do Brasil, nenhuma dessas situações ocorre.

### Lacunas temporais
Várias séries (combinações de categoria, tipo e substância) não cobrem todo o período de 1970 a 2024. Essas lacunas não aparecem como valores ausentes, e sim como **anos que não existem na planilha**, o que indica que o EDGAR só registra uma categoria nos anos em que há emissão estimada. Por isso, o grupo interpretou a ausência de registro como **ausência de emissão** e preencheu esses anos com 0, em vez de interpolar ou usar a média, o que criaria emissões que possivelmente nunca ocorreram. Assim, todas as séries passam a ter exatamente 55 anos (660 meses). As linhas criadas ficam marcadas na coluna `linha_imputada`, para separar o dado original do preenchido.

### Formato longo
No formato original, cada linha é uma categoria em um ano, com os 12 meses em colunas. O tratamento transforma isso em uma linha por mês, com a coluna `data` no primeiro dia do mês. O código confere que o total de emissões não muda nessa transformação.

### CO₂ equivalente
Para comparar com a meta da NDC, expressa em CO₂ equivalente, o CH₄ e o N₂O são convertidos com o potencial de aquecimento global do AR5 (100 anos): CH₄ = 28 e N₂O = 265. O CO₂ (fóssil e de biomassa) tem peso 1. O código confere que o CO₂ não muda ao juntar os gases.

### Resultado
Duas bases em `dados/processados/`: a principal, com os quatro gases (64.680 linhas × 10 colunas), e a versão anterior, só com CO₂ (22.440 × 9), mantida como registro. As colunas estão descritas em `docs/dicionario_de_dados.md`.

### Limitações
Os gases fluorados e o uso da terra (LULUCF) não foram incluídos. O CO₂ de biomassa é modelado, mas não entra nas somas comparadas com a NDC. Os valores mensais do EDGAR são estimados a partir dos totais anuais com perfis de sazonalidade de cada setor, e não medidos mês a mês.

## 2. Séries usadas nos modelos (`src/dados/carregar.py`)
A base é agregada por mês em quatro séries: CO₂ fóssil, CO₂ de biomassa, CH₄ e N₂O (todas em kt CO₂e/mês), formando uma tabela de 660 meses × 4 séries. Não foi criada uma série de total de gases: cada gás tem comportamento próprio e é modelado separadamente. Para a vigilância setorial, a base também é agregada por categoria IPCC no escopo da NDC (660 × 35).

## 2b. Análise exploratória (`src/analise_exploratoria.py`)
Estatísticas descritivas das 4 séries, histogramas com densidade (cortada em zero), evolução anual, perfil sazonal em 1970–1979 e 2015–2024, correlação entre as séries (níveis e variações anuais) e participação por gás e por setor do CO₂ de biomassa em 2024. Principais achados: as séries são muito correlacionadas nos níveis (0,90 a 0,99) por causa da tendência comum, mas pouco correlacionadas nas variações anuais (−0,12 a 0,58), o que justifica um modelo por série com o tempo como variável principal; a sazonalidade da biomassa mudou de um pico em junho–julho para picos em abril e outubro, o que justifica testar a interação t×mês; quase metade do CO₂ de biomassa vem da combustão na indústria (bagaço, lenha, carvão vegetal). Figuras `eda_*.png`.

## 3. Regressão linear

Código: `src/variaveis.py`, `src/modelos/regressao_linear.py`, `src/avaliacao/` e `src/experimentacao/`.

### Forma do modelo
Cada uma das quatro séries recebe um modelo próprio:

> Emissão(mês) = β₀ + β₁·t + γ₂·[fev] + … + γ₁₂·[dez] (+ δ·t×mês)

- **t**: tempo em décadas desde janeiro de 1970 (jan/1970 = 0, jan/1980 = 1). Usar décadas, e não meses, deixa o coeficiente β₁ legível: é quanto a emissão mensal muda a cada dez anos.
- **Dummies de mês**: 11 variáveis 0/1, de fevereiro a dezembro. Janeiro é a referência e fica no intercepto β₀.
- **Interação t×mês** (opcional): deixa o formato da sazonalidade mudar ao longo do tempo.

### Exploração inicial: 32 especificações (`especificacoes_iniciais.py`)
Antes do plano de experimentação, o grupo testou 32 variações: escala (nível ou log), tendência (reta ou parábola), sazonalidade (dummies ou Fourier com K = 2, 3, 4) e interação. A avaliação usou validação expansiva: treinos terminando em 1988, 1992, …, 2012, com previsão dos 72 meses seguintes, usando só dados até 2018. As diferenças entre as melhores especificações foram pequenas (décimos de ponto de MAPE), e o modelo em nível, com reta e dummies de mês, ficou entre os primeiros em CH₄ e N₂O. Por ser o mais simples de interpretar, ele virou a base. A interação melhorou a validação em cerca de 9% no CO₂ de biomassa e menos de 2% nas demais séries, e por isso passou a ser um hiperparâmetro do plano. As tabelas ficam em `resultados/tabelas/rl_especificacoes_iniciais.csv` e `rl_ganho_interacao.csv`.

### Cenários de tendência (cópia 1 do plano)
A dúvida principal era qual trecho do passado representa melhor o futuro. Por isso os hiperparâmetros são:

| Hiperparâmetro | Valores |
|---|---|
| Grau da tendência | 0 (sem tendência) ou 1 (reta) |
| Janela de ajuste | 5, 10, 15 anos ou a série toda |
| Interação t×mês | sim ou não (só com grau 1) |

As combinações formam três cenários: **A**, tendência de longo prazo (reta com a série toda); **B**, tendência recente (reta com os últimos 5, 10 ou 15 anos); **C**, estabilização (sem tendência, média por mês dos últimos 5, 10 ou 15 anos). São 11 combinações por série, ou 44 experimentos.

### Cópias 2 e 3: origem da emissão e seleção de variáveis
Para testar se mais informação melhoraria o modelo, a série foi desagregada em **origens** (código IPCC + fóssil/bio), com uma linha por mês × origem. As variáveis candidatas passam a ser t, os 11 meses, uma indicadora para cada origem e t×origem (uma tendência própria para cada origem). O modelo prevê cada origem e as previsões são somadas para obter o total do mês.

Como o número de candidatas cresce muito (até 54 no CO₂ fóssil), entram dois métodos de seleção, sempre dentro de um `Pipeline` para que o seletor seja ajustado só no treino de cada fold:
- **Cópia 2 — SelectKBest** (`f_regression`): mantém as k variáveis com maior correlação individual com a emissão.
- **Cópia 3 — RFE**: padroniza as variáveis (`StandardScaler`, para que os coeficientes sejam comparáveis), ajusta a regressão e elimina 20% das variáveis de menor peso por rodada, até restarem k.

Hiperparâmetros: k = 5, 10, 20, 40 ou todas; janela de 10 anos ou série toda. São 10 combinações por série, 40 experimentos em cada cópia.

### Validação cruzada, teste e projeção
- **Validação cruzada** (`TimeSeriesSplit`, 3 folds de 72 meses, só dentro de 1970–2018): os folds validam 2001–2006, 2007–2012 e 2013–2018. O treino sempre vem antes da validação, sem embaralhar, para não usar o futuro para prever o passado. O critério é o **MAPE_CV** (média do MAPE dos três folds), e o experimento com menor MAPE_CV de cada série é o **escolhido**.
- **Teste**: ajuste até 2018 e avaliação uma única vez em 2019–2024. O teste tem 72 meses, o mesmo horizonte da projeção 2025–2030.
- **Projeção**: o modelo escolhido é reajustado com 1970–2024 e prevê 2025–2030.
- **Robustez**: o mesmo experimento é avaliado com o treino terminando em 2008, 2010, …, 2018 (6 cortes, sempre prevendo 72 meses). O corte de 2018 coincide com o teste. *Vitórias* conta em quantos cortes o experimento teve o menor erro da série.

As funções de validação recebem uma função `prever(idx_treino, idx_alvo)`, então servem para qualquer modelo (são as mesmas usadas na árvore e no XGBoost).

### Sensibilidade ao número de folds (`src/avaliacao/variacao_folds.py`)
Os 44 experimentos da cópia 1 e os 12 modelos escolhidos (3 algoritmos × 4 séries) foram reavaliados com 3, 5 e 7 folds de 72 meses (7 é o máximo que cabe em 1970–2018 deixando 7 anos no primeiro treino). A regressão linear tem o menor MAPE_CV nas quatro séries com qualquer número de folds, e o escolhido da regressão só muda na biomassa (RL-15 → RL-14, mesma janela de 5 anos, sem interação).

### Métricas (`src/avaliacao/metricas.py`)
MAE e RMSE ficam na unidade da série (kt/mês) e servem para comparar modelos da mesma série. O **MAPE** (erro percentual médio) é a métrica principal, porque permite comparar séries de tamanhos muito diferentes. O R² do teste é registrado, mas é pouco informativo: em 72 meses sem tendência forte, a variância da série é pequena e o R² pode ficar negativo mesmo com MAPE baixo.

### Resultado
| Série | Escolhido (cópia 1) | Configuração | MAPE_CV | MAPE teste | 2030 (Mt) |
|---|---|---|---|---|---|
| CO₂ fóssil | RL-10 | B, 15 anos, com interação | 6,00% | 19,67% | 482,4 |
| CO₂ de biomassa | RL-15 | B, 5 anos, com interação | 8,17% | 8,59% | 1.206,3 |
| CH₄ (CO₂e) | RL-24 | A, série toda, com interação | 2,44% | 2,43% | 679,9 |
| N₂O (CO₂e) | RL-39 | B, 10 anos, sem interação | 2,08% | 4,34% | 188,9 |

As variáveis de origem **não melhoraram o MAPE_CV em nenhuma série**. Nas duas cópias com seleção, o escolhido foi quase sempre k = todas, e nesse caso a soma das previsões por origem reproduz o modelo da cópia 1 com a mesma janela e sem interação (mesmo MAPE e mesma projeção). Por isso a **cópia 1 é o modelo final**.

O CO₂ fóssil tem o maior erro no teste: a reta dos últimos 15 anos (2004–2018) carrega a forte alta de 2004–2014 e prevê emissões subindo até cerca de 600 Mt em 2024, enquanto as reais caíram depois de 2014 e ficaram perto de 450–500 Mt. A robustez mostra o mesmo: os erros do fóssil variam muito de um corte para outro, o que indica uma série com mudanças de regime, difícil de prever com tendência linear.

### Como gerar
```bash
python -m src.experimentacao.especificacoes_iniciais   # 32 especificações (cerca de 10 s)
python -m src.experimentacao.gerar_plano               # 124 experimentos (cerca de 1 min)
```
Saídas: `resultados/plano_experimentacao/Plano_Experimentacao_Regressao_Linear.xlsx` (com legenda) e as tabelas `plano_rl_*.csv` e `rl_*.csv` em `resultados/tabelas/`.

## 4. Árvore de regressão e XGBoost

Código: `src/modelos/arvore_regressao.py`, `src/modelos/xgboost_modelo.py`, `src/modelos/selecao.py` e `src/experimentacao/gerar_plano_arvores.py`.

### Por que testar outros algoritmos
A regressão linear supõe que a emissão muda em linha reta e que o efeito de cada mês é fixo. Algoritmos baseados em árvores não fazem essa suposição: dividem os dados em faixas de t e de mês e preveem a média de cada faixa. Isso permite capturar mudanças bruscas, como a queda do CO₂ fóssil depois de 2014.

### Protocolo
O mesmo da regressão linear, para que a comparação seja justa:
- **Variáveis candidatas**: t + 11 dummies de mês (12 variáveis).
- **Seleção de variáveis**: nenhuma, SelectKBest (f_regression) ou RFE, com k = 6 ou 9, dentro do `Pipeline`. No RFE, quem ranqueia as variáveis é uma árvore de profundidade 5 (na árvore) ou um XGBoost de 50 árvores (no XGBoost).
- **Validação**: os mesmos 3 folds, o mesmo teste 2019–2024 e a mesma projeção para 2030. O escolhido de cada série é o de menor MAPE_CV.

### Hiperparâmetros
| Algoritmo | Hiperparâmetro | Valores | O que controla |
|---|---|---|---|
| Árvore | max_depth | 3, 5, 7, 10 | número de divisões em sequência (complexidade) |
| | min_samples_split | 2, 10 | mínimo de meses para dividir um nó |
| | min_samples_leaf | 2, 5 | mínimo de meses em cada folha |
| | ccp_alpha | 0, 0,01 | poda por custo-complexidade |
| XGBoost | n_estimators | 100, 200, 300 | número de árvores somadas |
| | max_depth | 3, 5 | profundidade de cada árvore |
| | learning_rate | 0,05, 0,1 | peso de cada nova árvore |

No XGBoost ficam fixos `subsample = 0,8`, `colsample_bytree = 0,8` e `reg_lambda = 1`, que reduzem o sobreajuste. São 32 × 5 × 4 = 640 experimentos de árvore e 12 × 5 × 4 = 240 de XGBoost.

### Limitação principal: árvores não extrapolam
Uma árvore só consegue prever valores que já viu no treino: para qualquer t depois de 2024, ela cai na mesma folha de dezembro de 2024. Por isso a projeção das árvores é, na prática, **uma repetição do último patamar**. O código confirma isso (`comparacao_extrapolacao.csv`): empurrar t dez anos para frente não muda nada na previsão de 2030.

## 5. Comparação entre algoritmos (`src/avaliacao/comparacao.py`)

Para cada série, a comparação reajusta o escolhido pela validação cruzada de cada algoritmo e calcula, nas mesmas divisões: o MAPE dos folds, o MAPE de treino, o MAE, o RMSE, o MAPE e o R² do teste, e a projeção para 2030.

### Intervalo de confiança do MAPE
O MAPE do teste é a média de 72 erros mensais, mas meses vizinhos não são independentes. Por isso o intervalo de 95% é calculado por **bootstrap de blocos móveis**: sorteiam-se blocos de 12 meses seguidos (preservando a sazonalidade e a dependência), recalcula-se o MAPE 2.000 vezes e tomam-se os percentis 2,5% e 97,5% (`src/avaliacao/estatistica.py`).

### Teste de hipóteses
Para cada série, a regressão linear é comparada à árvore e ao XGBoost com o **teste de Wilcoxon pareado** sobre os 72 erros percentuais absolutos do teste. H₀: os dois modelos têm a mesma mediana de erro. Como são 8 testes ao mesmo tempo, os p-valores são corrigidos por **Holm**. Como os erros mensais são correlacionados, os p-valores são aproximados; o intervalo por blocos complementa a análise. *(Os testes HAC/Newey-West usados na apresentação serão incluídos depois.)*

### Resultado
- **CH₄, N₂O e CO₂ de biomassa**: a regressão linear tem o menor erro na validação e no teste, com diferença significativa no Wilcoxon.
- **CO₂ fóssil**: a regressão linear vence na validação (6,0% contra 7–8%), mas é a pior no teste (19,7% contra cerca de 5%). Isso não significa que as árvores preveem melhor: como não extrapolam, elas repetem o patamar de 2018, e esse patamar foi justamente o que aconteceu em 2019–2024, quando as emissões pararam de crescer.
- **Importância das variáveis**: na árvore, t responde por 89% a 100% da importância; os modelos de árvore usam quase só o tempo, que é exatamente a variável que eles não conseguem projetar para frente.

Por isso a **regressão linear é o modelo recomendado** para a projeção de 2030: é a única que projeta tendência, é interpretável e venceu em 3 das 4 séries. Os resíduos da regressão no teste estão em `comparacao_residuos_rl.csv` e na figura `comparacao_4_residuos_RL.png`.

### Figuras (em `docs/figuras/`)
`comparacao_1_metricas.png` (MAPE da validação e do teste com IC), `comparacao_2_projecoes_2030.png`, `comparacao_3_importancia_variaveis.png` e `comparacao_4_residuos_RL.png`.

### Como gerar
```bash
python -m src.experimentacao.gerar_plano_arvores   # árvore (~40 s) e XGBoost (~2 min)
python -m src.avaliacao.comparacao                 # comparação, tabelas e figuras (~10 s)
```

## 6. Projeção para 2030 e comparação com a NDC

Código: `src/projecao/projecao_2030.py` e `src/projecao/ndc.py`.

### Projeção
Em cada série, o **cenário central** é o experimento escolhido pela validação cruzada (cópia 1 do plano). Para mostrar a incerteza sobre qual trecho do passado representa o futuro, cada um dos três cenários (A, B e C) também é projetado, na sua melhor configuração pela validação cruzada, e a **faixa entre cenários** vai do menor ao maior deles. Todos os modelos são reajustados com 1970–2024 antes de projetar 2025–2030.

| Série | Central | 2024 (Mt) | 2030 central (Mt) | Faixa entre cenários (Mt) |
|---|---|---|---|---|
| CO₂ fóssil | B (RL-10) | 491,5 | 482,4 | 481,0 a 577,6 |
| CO₂ de biomassa | B (RL-15) | 1.003,1 | 1.206,3 | 908,0 a 1.206,3 |
| CH₄ (CO₂e) | A (RL-24) | 619,0 | 679,9 | 608,0 a 679,9 |
| N₂O (CO₂e) | B (RL-39) | 169,1 | 188,9 | 162,3 a 188,9 |

A projeção é **condicional**: mostra o que acontece se a tendência escolhida continuar, e não considera mudanças de política, economia ou clima. No gráfico anual, o salto entre 2024 e 2025 nos cenários A e C aparece porque esses cenários seguem a reta (ou a média) ajustada, e não o último valor observado.

Os coeficientes do modelo central (β₀, β₁ e os efeitos de mês) ficam em `projecao_coeficientes_central.csv`.

### NDC
A NDC brasileira prevê 1,20 GtCO₂e líquidos em 2030 (−53,1% sobre 2005), incluindo uso da terra e remoções. Nosso escopo é parcial (CO₂ fóssil, CH₄ e N₂O, sem uso da terra nem gases fluorados), então **a comparação é só de ordem de grandeza** e não verifica o cumprimento da meta. A tabela `ndc_comparacao.csv` mostra 2005, 2024 e 2030 (central e faixa) e uma referência proporcional de −53,1% sobre 2005. O escopo parcial sai de 994 Mt em 2005 para 1.280 Mt em 2024 e 1.351 Mt em 2030 no cenário central. *(O gráfico da NDC usado na apresentação ficou em aberto.)*

## 7. Vigilância setorial

Código: `src/vigilancia/setores.py` e `src/vigilancia/retrospectivo.py`.

### Ideia
Os grandes emissores (gado, transporte, fertilizantes) já são conhecidos. A pergunta útil para o planejamento é **quais setores estão crescendo mais rápido**. Para isso, o mesmo modelo de regressão é aplicado a cada um dos 35 setores IPCC do escopo da NDC.

### Modelo
Cenário B: tendência + mês, ajustada nos últimos 10 anos, sem interação. Como a regressão é aditiva, a soma das projeções setoriais é igual à do cenário B aplicado às séries agregadas (1.328 Mt em 2030). A sensibilidade é medida repetindo a projeção com janelas de 5 e 15 anos.

### Classificação
- **Relevante**: emitiu pelo menos 1 Mt em 2024.
- **Limiar de alerta**: crescer pelo menos o **dobro do conjunto** até 2030 (2 × 3,8% ≈ 7,6%) e pelo menos 1 Mt.
- **Em ascensão (vigiar)**: passa do limiar e não está entre os 3 maiores emissores. **Grande e crescendo**: passa do limiar e está entre os 3 maiores.
- **Robusto à janela**: continua acima do limiar com as janelas de 5, 10 e 15 anos.

Em ascensão: calagem (+34%), ureia (+29%), N₂O indireto de solos (+17%), esgoto (+14%), aterros (+12%), cimento e queima de biomassa (estes dois não robustos à janela). Grandes e crescendo: fertilizantes (+13%) e gado (+8%, perto do limiar e não robusto).

### Teste retrospectivo
Para saber se o alerta é confiável, o modelo foi ajustado só com dados até 2018 e comparado com o que aconteceu até 2024. Dos 6 setores que mais cresceram, ele apontou 5 (gado, transporte rodoviário, fertilizantes, aterros e esgoto). O alarme falso foi a geração de eletricidade, porque os dados até 2018 incluíam a alta das termelétricas na crise hídrica de 2014–2015; o setor que ele não apontou foi a produção de cimento. A direção (alta ou queda) foi correta em 78% dos setores. Por isso a proposta é um serviço de **vigilância contínua**, que reajusta o modelo a cada nova base de dados.

### Como gerar
```bash
python -m src.projecao.projecao_2030
python -m src.projecao.ndc
python -m src.vigilancia.setores
python -m src.vigilancia.retrospectivo
```
Figuras em `docs/figuras/`: `series_mensais_1970_2024.png`, `projecao_mensal_2030.png`, `projecao_anual.png`, `vigilancia_0_pizza_grupos.png` a `vigilancia_4_teste_retrospectivo.png`.

## 8. Decisões e evolução do projeto

Registro das principais escolhas feitas ao longo do projeto: o que foi decidido, quais alternativas foram consideradas e por quê. Os itens marcados com *(justificativa técnica)* não foram discutidos explicitamente pelo grupo na época; o texto registra o motivo técnico mais provável.

### 8.1 Escopo: de só CO₂ para quatro gases
- **Decisão:** a primeira versão modelava só o CO₂ (fóssil e de biomassa). Depois foram incluídos CH₄ e N₂O, convertidos em CO₂ equivalente.
- **Motivo:** a meta da NDC é expressa em CO₂ equivalente e cobre vários gases. Só com CO₂ a comparação com a meta ficaria muito incompleta. A base só de CO₂ foi mantida em `dados/processados/` como registro.
- **Fora do escopo:** gases fluorados (pequenos e com série só a partir de 1990) e uso da terra (o EDGAR mensal não traz LULUCF).

### 8.2 Uma série por gás, sem série total
- **Decisão:** modelar CO₂ fóssil, CO₂ de biomassa, CH₄ e N₂O separadamente.
- **Motivo:** cada gás tem tendência e sazonalidade próprias (a biomassa varia com as safras, o CH₄ acompanha o rebanho). Uma série total misturaria esses comportamentos. Os totais são obtidos somando as projeções de cada gás.

### 8.3 Corte em 2018 e horizonte de 72 meses
- **Decisão:** treino até 2018, teste em 2019–2024 e folds de validação de 72 meses.
- **Motivo:** a projeção vai de 2025 a 2030, ou seja, 72 meses à frente. Testar e validar no mesmo horizonte mede o erro que o modelo teria na situação real de uso. O período de teste é reservado e usado uma única vez.

### 8.4 Forma do modelo: nível, reta e dummies de mês
- **Decisão:** entre as 32 especificações iniciais (log ou nível, reta ou parábola, dummies ou Fourier, com ou sem interação), ficou o modelo em nível com reta e dummies de mês.
- **Motivo:** as diferenças de MAPE entre as melhores especificações eram de décimos de ponto. O modelo escolhido é o mais simples de interpretar (cada coeficiente tem leitura direta em kt/mês) e a parábola, embora às vezes ajuste bem o passado, cria curvas exageradas ao projetar 6 anos à frente.

### 8.5 Janelas de ajuste de 5, 10 e 15 anos
- **Decisão:** testar janelas de 5, 10 e 15 anos (cenários B e C), além da série toda (cenário A).
- **Motivo:** as primeiras versões ajustavam a tendência só com os últimos 5 anos, e um dos próximos passos definidos pelo grupo era aumentar o período de treino. As janelas de 10 e 15 anos e a série toda permitem verificar se mais anos de histórico melhoram a previsão ou se o passado distante já não representa o comportamento atual.

### 8.6 Critério de escolha: validação cruzada, e não o teste
- **Decisão:** no início, a configuração era fixada pelo grupo (cenário B com 10 anos e interação decidida série a série). Depois, a escolha de todos os hiperparâmetros (cenário, janela, interação, seleção de variáveis) passou a ser feita pelo menor MAPE na validação cruzada.
- **Motivo:** o uso da validação cruzada foi um requisito da professora. Além disso, escolher o modelo olhando o teste faria o erro de teste parecer menor do que é. Com a escolha pela validação, o teste de 2019–2024 continua sendo uma avaliação honesta.
- **Consequência:** no CO₂ fóssil, o escolhido pela validação (RL-10) não é o de menor erro no teste. O grupo manteve a escolha pela validação, por coerência com o critério.

### 8.7 Troca da validação expansiva pelo `TimeSeriesSplit`
- **Decisão:** as 32 especificações iniciais foram avaliadas com validação expansiva (7 origens, de 1988 a 2012). O plano de experimentação passou a usar `TimeSeriesSplit` com 3 folds de 72 meses. *(justificativa técnica)*
- **Motivo:** o `TimeSeriesSplit` é a ferramenta padrão do scikit-learn, gera folds de validação que não se sobrepõem e foi aplicado da mesma forma na regressão, na árvore e no XGBoost, o que torna a comparação entre algoritmos justa. A validação expansiva ficou como etapa exploratória.

### 8.8 Variáveis de origem e seleção de variáveis
- **Decisão:** testar a origem da emissão (código IPCC + fóssil/bio) como variável, com SelectKBest e RFE, e descartar essa versão.
- **Motivo:** a seleção de variáveis era parte do plano de experimentação. Como nenhuma das duas cópias melhorou a validação e, com todas as variáveis, o modelo por origem reproduz o modelo simples, o grupo ficou com o modelo mais simples.

### 8.9 Grades da árvore e do XGBoost *(justificativa técnica)*
- **Candidatas e seleção:** as mesmas variáveis da regressão (t + 11 meses) e os mesmos métodos de seleção, para que a diferença de desempenho venha do algoritmo e não das variáveis. Como há só 12 candidatas, k = 6 e 9 correspondem a manter metade e três quartos delas.
- **Árvore:** `max_depth` de 3 a 10 vai de uma árvore muito simples (até 8 folhas) a uma bem detalhada; `min_samples_split`, `min_samples_leaf` e `ccp_alpha` controlam o sobreajuste. Com cerca de 590 meses de treino, profundidades maiores que 10 decorariam a série.
- **XGBoost:** 100 a 300 árvores com taxa de aprendizado de 0,05 ou 0,1 são combinações usuais para séries curtas; profundidade 3 ou 5 mantém cada árvore simples. `subsample` e `colsample_bytree` de 0,8 e `reg_lambda` = 1 são valores padrão que reduzem o sobreajuste e ficaram fixos para limitar o tamanho da grade.
- **Tamanho:** a grade foi limitada para que o plano inteiro rode em poucos minutos.

### 8.10 Recomendação da regressão linear
- **Decisão:** usar a regressão linear para a projeção final, mesmo com a árvore e o XGBoost errando menos no teste do CO₂ fóssil.
- **Motivo:** a regressão venceu na validação em todas as séries e no teste em 3 das 4. As árvores não conseguem projetar tendência (repetem o último patamar), o que inviabiliza seu uso para 2030 em séries que estão crescendo.

### 8.11 Testes estatísticos: Wilcoxon no código, HAC na apresentação
- **Decisão:** o repositório usa o teste de Wilcoxon pareado com correção de Holm. Na apresentação, a comparação foi feita com testes sobre o diferencial de erro com erro-padrão HAC (Newey-West), calculados em planilha.
- **Motivo:** o Wilcoxon é simples e não supõe normalidade, mas trata os 72 meses como independentes. O teste com HAC corrige a autocorrelação entre meses vizinhos e é mais adequado para séries temporais. A inclusão do HAC no código está pendente (`src/avaliacao/estatistica.py`).

### 8.12 Faixa entre cenários na projeção
- **Decisão:** apresentar, além do central, a faixa entre os cenários A, B e C.
- **Motivo:** a validação escolhe um cenário, mas não elimina a incerteza sobre qual tendência vai continuar. A faixa mostra quanto a projeção de 2030 muda com essa escolha.

### 8.13 Vigilância setorial
- **Modelo único para todos os setores:** cenário B (tendência recente), janela de 10 anos e sem interação. O cenário B foi o escolhido pela validação cruzada em 3 das 4 séries. A janela de 10 anos é a intermediária entre as testadas, e a sensibilidade com 5 e 15 anos é mostrada junto. Sem interação, o modelo é aditivo: a soma das projeções dos setores é igual à projeção das séries agregadas, o que permite dizer quanto cada setor contribui para o aumento total. Como os 35 setores não passaram cada um por uma validação própria, o grupo preferiu um modelo único e simples a escolher uma configuração por setor.
- **Limiar de alerta (2 × o crescimento do conjunto, ≈ 7,6%):** um critério relativo, que se ajusta sozinho quando o modelo é atualizado com novos dados. Setores que crescem pelo menos o dobro do conjunto estão claramente acima do comportamento geral.
- **Mínimo de 1 Mt:** evita alertas para setores muito pequenos, em que pequenas variações absolutas viram grandes variações percentuais.
- **Teste retrospectivo:** valida a vigilância com o mesmo procedimento (ajuste até 2018) usado no teste dos modelos.

### 8.14 Reprodutibilidade
Todo o código usa semente fixa (`random_state = 42`), as divisões de treino e teste ficam em `src/config.py` e `python executar_tudo.py` refaz todos os resultados a partir das bases tratadas.
