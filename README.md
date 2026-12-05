# Emissões de gases de efeito estufa no Brasil até 2030

Projeto de Ciência de Dados do **Grupo D (AtmosLab)**. Prevê as emissões brasileiras de CO₂, CH₄ e N₂O até 2030 com dados mensais do EDGAR (1970–2024), compara a projeção com a meta da NDC e propõe um serviço de vigilância setorial para o Ministério do Meio Ambiente.

> **Pergunta do projeto:** caso as tendências recentes sejam mantidas, qual será o nível de emissões de CO₂, CH₄ e N₂O do Brasil em 2030 e quão próximo ele estará da meta da NDC?

## Resultados em resumo

- **Modelo:** regressão linear com tendência e efeito de cada mês, ajustada separadamente para CO₂ fóssil, CO₂ de biomassa, CH₄ e N₂O. A janela de ajuste e a interação tempo×mês foram escolhidas por validação cruzada temporal (124 experimentos).
- **Comparação:** a regressão linear superou a árvore de regressão e o XGBoost em 3 das 4 séries, e é a única que projeta tendência (árvores não extrapolam).
- **2030:** no escopo comparável à NDC (CO₂ fóssil + CH₄ + N₂O, sem uso da terra), a projeção central é de **1.351 Mt CO₂e**, contra 1.280 Mt em 2024.
- **Vigilância setorial:** esgoto, aterros e insumos agrícolas (ureia, calcário, N₂O de solos) crescem mais que o dobro do conjunto. Num teste retrospectivo, o modelo teria apontado 5 dos 6 setores que mais cresceram de 2018 a 2024.

Detalhes em [docs/resultados.md](docs/resultados.md).

![Projeção anual](docs/figuras/projecao_anual.png)

## Estrutura

```
├── executar_tudo.py     roda o projeto inteiro, na ordem
├── dados/
│   ├── brutos/          planilhas originais do EDGAR 2025
│   └── processados/     bases tratadas em parquet
├── src/
│   ├── config.py        caminhos, períodos, GWP e parâmetros fixos
│   ├── dados/           tratamento e carga das séries
│   ├── analise_exploratoria.py  análise exploratória das séries
│   ├── variaveis.py     variáveis explicativas (tempo, mês, interação, origem)
│   ├── modelos/         regressão linear, árvore de regressão e XGBoost
│   ├── avaliacao/       métricas, validação cruzada, comparação e estatística
│   ├── experimentacao/  exploração inicial e planos de experimentação
│   ├── projecao/        projeção 2030 e comparação com a NDC
│   ├── vigilancia/      vigilância setorial e teste retrospectivo
│   └── graficos/        figuras salvas em docs/figuras
├── resultados/
│   ├── plano_experimentacao/   planilhas dos planos (Excel)
│   └── tabelas/                tabelas em CSV
├── docs/
│   ├── dicionario_de_dados.md
│   ├── metodologia.md   explicação de cada etapa do código
│   ├── resultados.md    principais números e figuras
│   └── figuras/
└── notebooks/historico/ notebooks do Colab usados ao longo do projeto
```

## Como usar

Requer Python 3.10 ou mais recente. Os comandos são executados a partir da raiz do repositório.

```bash
pip install -r requirements.txt
python executar_tudo.py            # tudo, em cerca de 3 a 5 minutos
python executar_tudo.py --rapido   # só comparação, projeção e vigilância (usa os planos já salvos)
```

Ou etapa por etapa:

| Comando | O que faz | Tempo |
|---|---|---|
| `python -m src.dados.tratamento` | recria as bases em `dados/processados/` | ~2 min |
| `python -m src.analise_exploratoria` | estatísticas, distribuições, sazonalidade e correlação | ~10 s |
| `python -m src.experimentacao.especificacoes_iniciais` | 32 especificações iniciais da regressão | ~10 s |
| `python -m src.experimentacao.gerar_plano` | plano da regressão linear (124 experimentos) | ~1 min |
| `python -m src.experimentacao.gerar_plano_arvores` | plano da árvore e do XGBoost (880 experimentos) | ~2 min |
| `python -m src.avaliacao.comparacao` | comparação entre algoritmos | ~10 s |
| `python -m src.avaliacao.variacao_folds` | sensibilidade ao número de folds (3, 5, 7) | ~15 s |
| `python -m src.projecao.projecao_2030` | projeção 2025–2030 por cenário | ~5 s |
| `python -m src.projecao.ndc` | tabela de comparação com a NDC | ~5 s |
| `python -m src.vigilancia.setores` | vigilância dos 35 setores | ~5 s |
| `python -m src.vigilancia.retrospectivo` | teste retrospectivo da vigilância | ~5 s |

Para ler a base principal direto no Colab:

```python
import pandas as pd
url = "https://raw.githubusercontent.com/TapiTheDuck/ProjCDGrupoD/main/dados/processados/edgar_brasil_ghg_long.parquet"
df = pd.read_parquet(url)
```

## Documentação

- [Dicionário de dados](docs/dicionario_de_dados.md)
- [Metodologia](docs/metodologia.md)
- [Resultados](docs/resultados.md)

## Limitações

O escopo não inclui uso da terra (LULUCF) nem gases fluorados, então a comparação com a NDC é só de ordem de grandeza. Os dados mensais do EDGAR são estimados a partir de totais anuais. As projeções são condicionais: mostram o que acontece se a tendência escolhida continuar.

## Fonte dos dados

Crippa, M. et al. **EDGAR 2025 — Emissions Database for Global Atmospheric Research.** Joint Research Centre, Comissão Europeia.
