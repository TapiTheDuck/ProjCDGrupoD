"""Configurações do projeto: caminhos, séries, períodos e parâmetros fixos."""
from pathlib import Path

# ---------- Caminhos ----------
RAIZ = Path(__file__).resolve().parents[1]
DADOS_BRUTOS = RAIZ / "dados" / "brutos"
DADOS_PROCESSADOS = RAIZ / "dados" / "processados"
RESULTADOS = RAIZ / "resultados"
TABELAS = RESULTADOS / "tabelas"
PLANO_EXPERIMENTACAO = RESULTADOS / "plano_experimentacao"
FIGURAS = RAIZ / "docs" / "figuras"

# Planilhas originais do EDGAR 2025 (aba "IPCC 2006", emissões mensais em kt)
ARQUIVOS_BRUTOS = {
    "CO2": DADOS_BRUTOS / "IEA_EDGAR_CO2_m_1970_2024.xlsx",
    "CO2bio": DADOS_BRUTOS / "EDGAR_CO2bio_m_1970_2024.xlsx",
    "CH4": DADOS_BRUTOS / "EDGAR_CH4_m_1970_2024.xlsx",
    "N2O": DADOS_BRUTOS / "EDGAR_N2O_m_1970_2024.xlsx",
}
ABA_EDGAR = "IPCC 2006"
PAIS = "BRA"

# Bases tratadas
BASE_GHG = DADOS_PROCESSADOS / "edgar_brasil_ghg_long.parquet"   # base principal (4 gases)
BASE_CO2 = DADOS_PROCESSADOS / "edgar_brasil_co2_long.parquet"   # versão anterior, só CO2
URL_BASE_GHG = ("https://raw.githubusercontent.com/TapiTheDuck/ProjCDGrupoD/main/"
                "dados/processados/edgar_brasil_ghg_long.parquet")

# ---------- Período ----------
ANO_INICIAL, ANO_FINAL = 1970, 2024
CORTE = 2018                      # treino até 2018; teste 2019–2024
HORIZONTE = 72                    # meses: tamanho do teste, dos folds e da projeção 2025–2030
N_FOLDS = 3
ANO_PROJECAO = 2030
SEMENTE = 42

# ---------- Gases ----------
# Potencial de aquecimento global, AR5 (100 anos)
GWP = {"CO2": 1, "CO2bio": 1, "CH4": 28, "N2O": 265}

# Substância do EDGAR → série modelada
SERIE_DA_SUBSTANCIA = {"CO2": "fossil", "CO2bio": "bio", "CH4": "ch4_co2e", "N2O": "n2o_co2e"}
SERIES = ["fossil", "bio", "ch4_co2e", "n2o_co2e"]
TITULOS = {"fossil": "CO₂ fóssil", "bio": "CO₂ de biomassa",
           "ch4_co2e": "CH₄ (em CO₂e)", "n2o_co2e": "N₂O (em CO₂e)"}

# Escopo comparável à NDC: o CO2 de biomassa fica fora das somas (convenção dos inventários)
SUBSTANCIAS_NDC = ["CO2", "CH4", "N2O"]
META_NDC_2030 = 1200              # Mt CO2e, emissões líquidas de todos os gases e setores
REDUCAO_NDC_2030 = 0.531          # −53,1% sobre 2005

# ---------- Visual ----------
CORES_MODELOS = {"Regressão Linear": "#257de0", "Árvore de Regressão": "#f47230", "XGBoost": "#00b894"}
