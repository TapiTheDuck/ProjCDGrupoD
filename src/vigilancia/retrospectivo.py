"""Teste retrospectivo da vigilância: ajuste até 2018 e comparação com 2019–2024.

Uso: python -m src.vigilancia.retrospectivo
"""
import numpy as np
import pandas as pd

from src import config
from src.dados.carregar import series_por_setor
from src.vigilancia.setores import JANELA, MIN_MT, NOMES_SETOR, projetar_setor

N_TOP = 6


def teste_retrospectivo(setores):
    anual = setores.groupby(setores.index.year).sum() / 1000
    relevantes = anual.columns[anual.loc[2024] >= MIN_MT]
    idx = pd.date_range(f"{config.CORTE + 1}-01-01", f"{config.ANO_FINAL}-12-01", freq="MS")
    bt = pd.DataFrame({c: projetar_setor(setores[c], JANELA, fim=config.CORTE, idx_alvo=idx) for c in relevantes})
    ret = pd.DataFrame({"Setor": [NOMES_SETOR.get(c, c) for c in relevantes],
                        "2018 real (Mt)": anual.loc[2018, relevantes],
                        "2024 previsto em 2018 (Mt)": bt.loc[2024],
                        "2024 real (Mt)": anual.loc[2024, relevantes]}, index=relevantes)
    ret["Δ previsto (Mt)"] = ret["2024 previsto em 2018 (Mt)"] - ret["2018 real (Mt)"]
    ret["Δ real (Mt)"] = ret["2024 real (Mt)"] - ret["2018 real (Mt)"]
    ret["Erro 2024 (%)"] = (ret["2024 previsto em 2018 (Mt)"] / ret["2024 real (Mt)"] - 1) * 100
    return ret


def resumo(ret):
    top_prev = set(ret["Δ previsto (Mt)"].nlargest(N_TOP).index)
    top_real = set(ret["Δ real (Mt)"].nlargest(N_TOP).index)
    return dict(top_prev=top_prev, top_real=top_real, acertos=top_prev & top_real,
                direcao=(np.sign(ret["Δ previsto (Mt)"]) == np.sign(ret["Δ real (Mt)"])).mean() * 100,
                spearman=ret[["Δ previsto (Mt)", "Δ real (Mt)"]].corr(method="spearman").iloc[0, 1])


def main():
    from src.graficos import graficos_vigilancia as graf
    ret = teste_retrospectivo(series_por_setor())
    r = resumo(ret)
    ret.to_csv(config.TABELAS / "vigilancia_retrospectivo.csv", index_label="codigo_ipcc")
    fig = graf.retrospectivo(ret, r, N_TOP)
    nomes = lambda cs: ", ".join(ret.loc[sorted(cs), "Setor"]) or "—"
    print(f"Dos {N_TOP} setores que mais cresceram de 2018 a 2024, o modelo de 2018 apontou {len(r['acertos'])}.")
    print("  acertou:", nomes(r["acertos"]))
    print("  alarme falso:", nomes(r["top_prev"] - r["top_real"]))
    print("  não apontou:", nomes(r["top_real"] - r["top_prev"]))
    print(f"Direção correta em {r['direcao']:.0f}% dos setores | Spearman {r['spearman']:.2f}")
    print("Figura:", fig.name)


if __name__ == "__main__":
    main()
