# Dicionário de dados

## Fonte

**EDGAR 2025 — Emissions Database for Global Atmospheric Research** (Joint Research Centre, Comissão Europeia). Emissões mensais por país e por categoria IPCC 2006, de 1970 a 2024, aba `IPCC 2006` de cada planilha. As emissões estão em **kt (quilotoneladas) da substância por mês**.

| Arquivo em `dados/brutos/` | Conteúdo | Usado? |
|---|---|---|
| `IEA_EDGAR_CO2_m_1970_2024.xlsx` | CO₂ de origem fóssil | Sim |
| `EDGAR_CO2bio_m_1970_2024.xlsx` | CO₂ de biomassa | Sim |
| `EDGAR_CH4_m_1970_2024.xlsx` | Metano | Sim |
| `EDGAR_N2O_m_1970_2024.xlsx` | Óxido nitroso | Sim |
| `EDGAR_AR5g_F-gases_1990_2024.xlsx` | Gases fluorados | Não (fora do escopo; guardado como referência) |

## Bases tratadas (`dados/processados/`)

| Arquivo | Forma | Descrição |
|---|---|---|
| `edgar_brasil_ghg_long.parquet` | 64.680 linhas × 10 colunas | **Base principal.** Brasil, 4 substâncias, 98 séries (substância × tipo × categoria) × 660 meses |
| `edgar_brasil_co2_long.parquet` | 22.440 linhas × 9 colunas | Versão anterior, só CO₂ fóssil e de biomassa (sem `emissao_co2e`) |

Ambas são geradas por `python -m src.dados.tratamento`.

## Colunas da base principal

| Coluna | Tipo | Descrição |
|---|---|---|
| `data` | data | Primeiro dia do mês de referência (jan/1970 a dez/2024) |
| `ano` | inteiro | Ano de referência |
| `mes` | inteiro | Mês de referência (1 a 12) |
| `codigo_ipcc` | texto | Código da categoria de emissão na classificação IPCC 2006 (ex.: `3.A.1`) |
| `categoria` | texto | Nome da categoria em inglês (ex.: *Enteric Fermentation*) |
| `tipo` | texto | Origem da emissão: `fossil` ou `bio`. Existe nas quatro substâncias; no CH₄ e no N₂O, `bio` marca as categorias que o EDGAR atribui a fontes biogênicas |
| `substancia` | texto | `CO2` (fóssil), `CO2bio` (biomassa), `CH4` ou `N2O` |
| `emissao` | número | Emissão mensal em **kt da substância** |
| `emissao_co2e` | número | Emissão mensal em **kt CO₂ equivalente** = `emissao` × GWP |
| `linha_imputada` | booleano | `True` nas linhas criadas para completar anos sem registro (emissão = 0) |

### Potencial de aquecimento global (GWP)

Valores do 5º Relatório do IPCC (AR5), horizonte de 100 anos: CO₂ = 1, CO₂ de biomassa = 1, CH₄ = 28, N₂O = 265.

### Contagem por substância e tipo

| Substância | Tipo | Categorias | Linhas |
|---|---|---|---|
| CO₂ | fossil | 22 | 14.520 |
| CO₂ de biomassa | bio | 12 | 7.920 |
| CH₄ | fossil / bio | 22 / 11 | 21.780 |
| N₂O | fossil / bio | 21 / 10 | 20.460 |

## Unidades nos resultados

- Valores **mensais** (séries, MAE, RMSE, coeficientes): **kt/mês** (kt CO₂e/mês para CH₄ e N₂O).
- Totais **anuais** (projeções de 2030, NDC, vigilância): **Mt/ano**, soma dos 12 meses ÷ 1.000.

## Bases derivadas (montadas em `src/dados/carregar.py`)

| Função | Forma | Uso |
|---|---|---|
| `series_mensais()` | 660 × 4 | Uma série por gás: `fossil`, `bio`, `ch4_co2e`, `n2o_co2e` (kt CO₂e/mês). Base dos três modelos |
| `series_por_setor()` | 660 × 35 | Uma série por categoria IPCC no escopo da NDC (CO₂ fóssil + CH₄ + N₂O). Base da vigilância setorial |

## Fora do escopo

Uso da terra e florestas (LULUCF), gases fluorados e remoções. O CO₂ de biomassa é modelado, mas não entra nas somas comparadas com a NDC, por convenção dos inventários nacionais.
