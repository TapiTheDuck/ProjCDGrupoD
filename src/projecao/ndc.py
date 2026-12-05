"""Comparação da projeção com a NDC (escopo parcial: CO2 fóssil + CH4 + N2O).

Gera só a tabela; o gráfico da NDC ficou em aberto.
Uso: python -m src.projecao.ndc
"""
import pandas as pd

from src import config
from src.projecao.projecao_2030 import executar

ESCOPO = [config.SERIE_DA_SUBSTANCIA[s] for s in config.SUBSTANCIAS_NDC]   # fossil, ch4, n2o


def tabela_ndc(series, tabelas, central):
    linhas = []
    for n in ESCOPO:
        t = tabelas[n]
        linhas.append({"Série": config.TITULOS[n], "2005": series.loc["2005", n].sum() / 1000,
                       "2024": series.loc["2024", n].sum() / 1000,
                       "2030 central": t.loc[2030, central[n]] / 1000,
                       "2030 mín.": t.loc[2030].min() / 1000, "2030 máx.": t.loc[2030].max() / 1000})
    tab = pd.DataFrame(linhas).set_index("Série")
    tab.loc["Total (escopo parcial)"] = tab.sum()
    tab["Var. 2030 vs 2005 (%)"] = (tab["2030 central"] / tab["2005"] - 1) * 100
    tab["Referência −53,1% sobre 2005"] = tab["2005"] * (1 - config.REDUCAO_NDC_2030)
    return tab


def main():
    r = executar()
    tab = tabela_ndc(r["series"], r["tabelas"], r["central"])
    tab.to_csv(config.TABELAS / "ndc_comparacao.csv")
    tot = tab.loc["Total (escopo parcial)"]
    print("Mt CO₂e por ano:")
    print(tab.round(1).to_string())
    print(f"\nProjeção central 2030 (escopo parcial): {tot['2030 central']:,.0f} Mt "
          f"(faixa {tot['2030 mín.']:,.0f}–{tot['2030 máx.']:,.0f}) | meta da NDC: {config.META_NDC_2030:,} Mt "
          f"líquidos, com uso da terra (não é comparável diretamente).")


if __name__ == "__main__":
    main()
