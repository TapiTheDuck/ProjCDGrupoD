# Emissões de gases de efeito estufa no Brasil até 2030

Projeto de Ciência de Dados do **Grupo D (AtmosLab)**. Prevê as emissões brasileiras de CO₂, CH₄ e N₂O até 2030 com dados mensais do EDGAR (1970–2024), compara a projeção com a meta da NDC e propõe um serviço de vigilância setorial para o Ministério do Meio Ambiente.

> **Pergunta do projeto:** caso as tendências recentes sejam mantidas, qual será o nível de emissões de CO₂, CH₄ e N₂O do Brasil em 2030 e quão próximo ele estará da meta da NDC?

🚧 *Repositório em organização. Este README será completado ao final da reorganização.*

## Estrutura

```
├── dados/
│   ├── brutos/          planilhas originais do EDGAR 2025
│   └── processados/     bases tratadas em parquet
├── src/
│   ├── config.py        caminhos, períodos, GWP e parâmetros fixos
│   ├── dados/           tratamento e carga das séries
│   ├── variaveis.py     variáveis explicativas (tempo, mês, interação, origem)
│   ├── modelos/         regressão linear, árvore de regressão e XGBoost
│   ├── avaliacao/       métricas, validação cruzada, comparação e estatística
│   ├── projecao/        projeção 2030 e comparação com a NDC
│   ├── vigilancia/      vigilância setorial e teste retrospectivo
│   ├── graficos/        figuras salvas em docs/figuras
│   └── experimentacao/  exploração inicial e plano de experimentação
├── resultados/
│   ├── plano_experimentacao/   planilhas do plano (Excel)
│   └── tabelas/                tabelas em CSV
└── docs/                dicionário de dados, metodologia e figuras
```

## Como usar

Requer Python 3.10 ou mais recente.

```bash
pip install -r requirements.txt
python -m src.dados.tratamento                       # recria as bases em dados/processados/ (cerca de 2 min)
python -m src.experimentacao.especificacoes_iniciais  # 32 especificações iniciais da regressão (cerca de 10 s)
python -m src.experimentacao.gerar_plano              # plano da regressão linear, 124 experimentos (cerca de 1 min)
python -m src.experimentacao.gerar_plano_arvores      # plano da árvore e do XGBoost, 880 experimentos (cerca de 3 min)
python -m src.avaliacao.comparacao                    # comparação entre algoritmos, tabelas e figuras
python -m src.projecao.projecao_2030                  # projeção 2025–2030 por cenário
python -m src.projecao.ndc                            # tabela de comparação com a NDC
python -m src.vigilancia.setores                      # vigilância dos 35 setores
python -m src.vigilancia.retrospectivo                # teste retrospectivo da vigilância
```

Os comandos são executados a partir da raiz do repositório.

Para ler a base principal direto no Colab:

```python
import pandas as pd
url = "https://raw.githubusercontent.com/TapiTheDuck/ProjCDGrupoD/main/dados/processados/edgar_brasil_ghg_long.parquet"
df = pd.read_parquet(url)
```

## Documentação

- [Dicionário de dados](docs/dicionario_de_dados.md)
- [Metodologia](docs/metodologia.md)

## Fonte dos dados

Crippa, M. et al. **EDGAR 2025 — Emissions Database for Global Atmospheric Research.** Joint Research Centre, Comissão Europeia.
