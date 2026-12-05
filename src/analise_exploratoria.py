"""Análise exploratória das quatro séries mensais e das categorias IPCC.

Uso: python -m src.analise_exploratoria
"""
import pandas as pd

from src import config
from src.dados.carregar import carregar_base, series_mensais
from src.variaveis import tempo_em_decadas
from src.vigilancia.setores import NOMES_SETOR, grupo_setor

NOMES_CURTOS = {"fossil": "CO₂ fóssil", "bio": "CO₂ biomassa", "ch4_co2e": "CH₄", "n2o_co2e": "N₂O"}


def estatisticas(series):
    """Medidas descritivas de cada série (kt/mês)."""
    d = series.describe().T
    d["variância"] = series.var()
    d["assimetria"] = series.skew()
    d["coef. variação (%)"] = series.std() / series.mean() * 100
    return d.rename(index=config.TITULOS)


def correlacoes(series):
    """Correlação de Pearson entre as séries mensais e o tempo t, e entre as variações anuais."""
    niveis = series.rename(columns=NOMES_CURTOS).assign(**{"tempo t": tempo_em_decadas(series.index)}).corr()
    anual = series.groupby(series.index.year).sum()
    variacoes = anual.pct_change().dropna().rename(columns=NOMES_CURTOS).corr()
    return niveis, variacoes


def perfil_sazonal(series, inicio, fim):
    """Média de cada mês dividida pela média do período (100 = média)."""
    s = series[(series.index.year >= inicio) & (series.index.year <= fim)]
    return s.groupby(s.index.month).mean() / s.mean() * 100


def participacoes(df):
    """2024 (Mt CO2e): por gás e por setor do CO2 de biomassa."""
    a = df[df["ano"] == 2024]
    gas = a.groupby("substancia")["emissao_co2e"].sum() / 1000
    bio = (a[a["substancia"] == "CO2bio"].groupby("codigo_ipcc")["emissao_co2e"].sum() / 1000).sort_values(ascending=False)
    bio = pd.DataFrame({"Setor": [NOMES_SETOR.get(c, c) for c in bio.index], "2024 (Mt)": bio,
                        "Participação (%)": bio / bio.sum() * 100})
    grupos = a[a["substancia"].isin(config.SUBSTANCIAS_NDC)].assign(grupo=lambda x: x["codigo_ipcc"].map(grupo_setor))
    grupos = grupos.groupby("grupo")["emissao_co2e"].sum().sort_values(ascending=False) / 1000
    return gas, bio, grupos


def main():
    from src.graficos import graficos_exploratorios as graf
    df = carregar_base()
    series = series_mensais(df)
    est = estatisticas(series)
    niveis, variacoes = correlacoes(series)
    saz = {"1970–1979": perfil_sazonal(series, 1970, 1979), "2015–2024": perfil_sazonal(series, 2015, 2024)}
    gas, bio, grupos = participacoes(df)

    est.to_csv(config.TABELAS / "eda_estatisticas_descritivas.csv")
    niveis.to_csv(config.TABELAS / "eda_correlacao_niveis.csv")
    variacoes.to_csv(config.TABELAS / "eda_correlacao_variacoes_anuais.csv")
    pd.concat(saz, axis=1).to_csv(config.TABELAS / "eda_perfil_sazonal.csv")
    bio.to_csv(config.TABELAS / "eda_co2_biomassa_por_setor_2024.csv", index_label="codigo_ipcc")
    gas.to_csv(config.TABELAS / "eda_emissoes_por_gas_2024.csv")
    grupos.to_csv(config.TABELAS / "eda_emissoes_por_grupo_2024.csv")

    figs = [graf.distribuicoes(series), graf.series_anuais(series), graf.sazonalidade(saz),
            graf.correlacao(niveis, variacoes), graf.participacoes(gas, bio)]
    print(est.round(1).to_string())
    print("\nCorrelação dos níveis:\n", niveis.round(2).to_string())
    print("\nCorrelação das variações anuais:\n", variacoes.round(2).to_string())
    print("\nCO₂ de biomassa em 2024 por setor:\n", bio.head(8).round(1).to_string())
    print("\nFiguras:", ", ".join(f.name for f in figs))


if __name__ == "__main__":
    main()
