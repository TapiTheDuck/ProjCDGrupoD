"""Vigilância setorial: projeção 2030 de cada um dos 35 setores IPCC (escopo da NDC).

Mesmo modelo do cenário B: tendência + mês, últimos 10 anos, sem interação.
Uso: python -m src.vigilancia.setores
"""
import numpy as np
import pandas as pd

from src import config
from src.avaliacao.validacao_cruzada import indice_futuro
from src.dados.carregar import carregar_base, series_mensais, series_por_setor
from src.modelos.regressao_linear import ajustar_prever

JANELA = 10                  # tendência recente (cenário B)
JANELAS_SENS = [5, 10, 15]   # sensibilidade à janela
MIN_MT = 1.0                 # setor relevante: ≥ 1 Mt em 2024

NOMES_SETOR = {
    "1.A.1.a": "Geração de eletricidade e calor", "1.A.1.bc": "Refino e outras ind. de energia",
    "1.A.2": "Indústria e construção (combustão)", "1.A.3.a": "Aviação civil",
    "1.A.3.b_noRES": "Transporte rodoviário", "1.A.3.c": "Transporte ferroviário", "1.A.3.d": "Navegação",
    "1.A.3.e": "Outros transportes", "1.A.4": "Residencial, comercial e agro (combustão)",
    "1.A.5": "Energia não especificada", "1.B.1": "Combustíveis sólidos (fugitivas)",
    "1.B.2": "Petróleo e gás natural (fugitivas)", "2.A.1": "Produção de cimento", "2.A.2": "Produção de cal",
    "2.A.3": "Produção de vidro", "2.A.4": "Outros usos de carbonatos", "2.B": "Indústria química",
    "2.C": "Indústria metalúrgica", "2.D": "Produtos não energéticos e solventes",
    "2.G": "Outros produtos industriais", "3.A.1": "Fermentação entérica (gado)",
    "3.A.2": "Manejo de dejetos animais", "3.C.1": "Queima de biomassa", "3.C.2": "Calagem (calcário no solo)",
    "3.C.3": "Aplicação de ureia", "3.C.4": "N₂O direto de solos (fertilizantes)",
    "3.C.5": "N₂O indireto de solos", "3.C.6": "N₂O indireto de dejetos", "3.C.7": "Cultivo de arroz",
    "4.A": "Aterros (resíduos sólidos)", "4.B": "Tratamento biológico de resíduos",
    "4.C": "Incineração e queima de resíduos", "4.D": "Tratamento de efluentes (esgoto)",
    "4.E": "Outros resíduos", "5.A": "N₂O indireto (deposição de N)",
}


def grupo_setor(cod):
    if cod in ("3.A.1", "3.A.2", "3.C.6"):
        return "Pecuária"
    if cod.startswith(("3.", "5.")):
        return "Agricultura e solos"
    if cod.startswith("4."):
        return "Resíduos e saneamento"
    if cod.startswith("1.A.3"):
        return "Transporte"
    return "Energia e indústria"


def projetar_setor(y, janela, fim=config.ANO_FINAL, idx_alvo=None):
    """Ajusta até `fim` e devolve o total anual previsto (Mt CO2e)."""
    idx_alvo = indice_futuro() if idx_alvo is None else idx_alvo
    prev, _ = ajustar_prever(y, y.index[y.index.year <= fim], idx_alvo, dict(grau=1, janela=janela, inter=False))
    return prev.groupby(prev.index.year).sum() / 1000


def tabela_vigilancia(setores):
    anual = setores.groupby(setores.index.year).sum() / 1000
    relevantes = anual.columns[anual.loc[2024] >= MIN_MT]
    proj = {j: pd.DataFrame({c: projetar_setor(setores[c], j) for c in setores.columns}) for j in JANELAS_SENS}
    total24, total30 = anual.loc[2024].sum(), proj[JANELA].loc[2030].sum()
    var_total = (total30 / total24 - 1) * 100
    limiar = 2 * var_total                    # cresce pelo menos o dobro do conjunto

    v = pd.DataFrame({"Setor": [NOMES_SETOR.get(c, c) for c in setores.columns],
                      "Grupo": [grupo_setor(c) for c in setores.columns],
                      "2014 (Mt)": anual.loc[2014], "2024 (Mt)": anual.loc[2024],
                      "2030 proj. (Mt)": proj[JANELA].loc[2030]}, index=setores.columns)
    v["Δ 2014→2024 (Mt)"] = v["2024 (Mt)"] - v["2014 (Mt)"]
    v["Δ 2024→2030 (Mt)"] = v["2030 proj. (Mt)"] - v["2024 (Mt)"]
    v["Var. 2024→2030 (%)"] = v["Δ 2024→2030 (Mt)"] / v["2024 (Mt)"] * 100
    v["Participação 2024 (%)"] = v["2024 (Mt)"] / total24 * 100
    pos = v["Δ 2024→2030 (Mt)"].clip(lower=0)
    v["Parte do aumento (%)"] = pos / pos.sum() * 100
    for j in JANELAS_SENS:
        v[f"2030 jan. {j} (Mt)"] = proj[j].loc[2030]
    cols_j = [f"2030 jan. {j} (Mt)" for j in JANELAS_SENS]
    v["Sensib. 2030 mín."], v["Sensib. 2030 máx."] = v[cols_j].min(axis=1), v[cols_j].max(axis=1)

    maiores = v.loc[relevantes, "2024 (Mt)"].nlargest(3).index      # os 3 maiores emissores
    def classificar(c):
        r = v.loc[c]
        if c not in relevantes:
            return "Pequeno (< 1 Mt)"
        acelera = r["Var. 2024→2030 (%)"] >= limiar and r["Δ 2024→2030 (Mt)"] >= 1
        if acelera:
            return "Grande e crescendo" if c in maiores else "Em ascensão (vigiar)"
        return "Em queda" if r["Δ 2024→2030 (Mt)"] < 0 else "Estável ou crescimento lento"
    v["Classificação"] = [classificar(c) for c in v.index]
    v["Robusto à janela"] = [c in relevantes and all((v.loc[c, cj] / v.loc[c, "2024 (Mt)"] - 1) * 100 >= limiar
                                                     for cj in cols_j) for c in v.index]
    info = dict(anual=anual, relevantes=relevantes, proj=proj, limiar=limiar, var_total=var_total,
                total24=total24, total30=total30)
    return v, info


def resumo_por_grupo(v, total24):
    g = v.groupby("Grupo")[["2024 (Mt)", "2030 proj. (Mt)", "Δ 2014→2024 (Mt)", "Δ 2024→2030 (Mt)"]].sum()
    g["Var. 2024→2030 (%)"] = g["Δ 2024→2030 (Mt)"] / g["2024 (Mt)"] * 100
    g["Participação 2024 (%)"] = g["2024 (Mt)"] / total24 * 100
    return g.sort_values("Participação 2024 (%)", ascending=False)


def main():
    from src.graficos import graficos_vigilancia as graf
    df = carregar_base()
    setores, series = series_por_setor(df), series_mensais(df)
    escopo = [config.SERIE_DA_SUBSTANCIA[s] for s in config.SUBSTANCIAS_NDC]
    assert np.allclose(setores.sum(axis=1), series[escopo].sum(axis=1)), "setores ≠ fóssil + CH4 + N2O"

    v, info = tabela_vigilancia(setores)
    grupos = resumo_por_grupo(v, info["total24"])
    v.to_csv(config.TABELAS / "vigilancia_setores.csv", index_label="codigo_ipcc")
    grupos.to_csv(config.TABELAS / "vigilancia_grupos.csv")

    alerta = v[v["Classificação"].isin(["Em ascensão (vigiar)", "Grande e crescendo"])]
    figs = [graf.pizza_grupos(grupos, info["total24"]), graf.matriz(v, info),
            graf.aumento_por_setor(v, info), graf.trajetorias(v, alerta, info)]
    print(f"Escopo: {info['total24']:,.0f} Mt em 2024 → {info['total30']:,.0f} Mt em 2030 "
          f"({info['var_total']:+.1f}%). Limiar de alerta: {info['limiar']:.1f}%.")
    print(alerta.sort_values("Var. 2024→2030 (%)", ascending=False)
          [["Setor", "2024 (Mt)", "2030 proj. (Mt)", "Var. 2024→2030 (%)", "Classificação", "Robusto à janela"]]
          .round(1).to_string())
    print("\nFiguras:", ", ".join(f.name for f in figs))


if __name__ == "__main__":
    main()
