"""Tratamento: planilhas mensais do EDGAR → bases em formato longo (parquet).

Uso, a partir da raiz do repositório:
    python -m src.dados.tratamento
Detalhes das decisões em docs/metodologia.md (seção "Tratamento dos dados").
"""
import numpy as np
import pandas as pd

from src import config

MESES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CHAVES = ["ipcc_code_2006_for_standard_report", "ipcc_code_2006_for_standard_report_name",
          "fossil_bio", "Substance"]
COLUNAS_CONSTANTES = ["IPCC_annex", "C_group_IM24_sh", "Country_code_A3", "Name"]
RENOMEAR = {"Year": "ano", "ipcc_code_2006_for_standard_report": "codigo_ipcc",
            "ipcc_code_2006_for_standard_report_name": "categoria",
            "fossil_bio": "tipo", "Substance": "substancia"}
COLUNAS_LONGO = ["data", "ano", "mes", "codigo_ipcc", "categoria", "tipo", "substancia",
                 "emissao", "linha_imputada"]


def ler_planilha_edgar(caminho, aba=config.ABA_EDGAR, pais=config.PAIS):
    """Lê a aba do EDGAR, localiza o cabeçalho e mantém só o país escolhido."""
    previa = pd.read_excel(caminho, sheet_name=aba, header=None, nrows=30)
    linha = previa.index[previa.eq("Country_code_A3").any(axis=1)]
    if len(linha) == 0:
        raise ValueError(f"Cabeçalho (Country_code_A3) não encontrado em {caminho}")
    df = pd.read_excel(caminho, sheet_name=aba, header=int(linha[0]))
    df = df[df["Country_code_A3"] == pais].reset_index(drop=True)
    return df.drop(columns=COLUNAS_CONSTANTES)


def conferir(df):
    """Conferências do perfilamento: sem ausentes, negativos ou anos repetidos."""
    assert df[MESES].notna().all().all(), "Há valores ausentes nos meses"
    assert (df[MESES] >= 0).all().all(), "Há emissões negativas"
    assert not df.duplicated(CHAVES + ["Year"]).any(), "Há séries com anos repetidos"


def completar_lacunas(df):
    """Cria os anos ausentes de cada série com emissão 0 e marca em `linha_imputada`."""
    anos = pd.DataFrame({"Year": range(config.ANO_INICIAL, config.ANO_FINAL + 1)})
    grade = df[CHAVES].drop_duplicates().merge(anos, how="cross")
    completo = grade.merge(df, on=CHAVES + ["Year"], how="left", indicator=True)
    completo["linha_imputada"] = completo["_merge"].eq("left_only")
    completo[MESES] = completo[MESES].fillna(0)
    return completo.drop(columns="_merge")


def para_formato_longo(df):
    """Uma coluna por mês → uma linha por mês (data no primeiro dia do mês)."""
    id_vars = [c for c in df.columns if c not in MESES]
    longo = df.melt(id_vars=id_vars, value_vars=MESES, var_name="mes_abrev", value_name="emissao")
    longo["mes"] = longo["mes_abrev"].map({m: i + 1 for i, m in enumerate(MESES)})
    longo["data"] = pd.to_datetime(dict(year=longo["Year"], month=longo["mes"], day=1)).astype("datetime64[ns]")
    return longo.rename(columns=RENOMEAR)[COLUNAS_LONGO]


def tratar(substancias):
    """Lê, confere, completa e converte para o formato longo as substâncias indicadas."""
    df = pd.concat([ler_planilha_edgar(config.ARQUIVOS_BRUTOS[s]) for s in substancias],
                   ignore_index=True)
    conferir(df)
    completo = completar_lacunas(df)
    longo = para_formato_longo(completo)
    assert np.isclose(longo["emissao"].sum(), completo[MESES].to_numpy().sum()), "Total alterado"
    assert (longo.groupby(["substancia", "tipo", "codigo_ipcc"]).size() == 660).all()
    return longo


def gerar_bases(salvar=True):
    """Gera a base só de CO2 (versão anterior) e a base com os 4 gases em CO2e."""
    co2 = (tratar(["CO2", "CO2bio"])
           .sort_values(["tipo", "codigo_ipcc", "data"]).reset_index(drop=True))
    gases = tratar(["CH4", "N2O"])

    ghg = pd.concat([co2, gases], ignore_index=True)
    ghg["emissao_co2e"] = ghg["emissao"] * ghg["substancia"].map(config.GWP)
    assert ghg["emissao_co2e"].notna().all(), "Substância sem GWP definido"
    ghg = (ghg[COLUNAS_LONGO[:-1] + ["emissao_co2e", "linha_imputada"]]
           .sort_values(["substancia", "tipo", "codigo_ipcc", "data"]).reset_index(drop=True))

    # O CO2 não pode mudar ao juntar os gases
    so_co2 = ghg[ghg["substancia"].isin(["CO2", "CO2bio"])]
    assert np.isclose(so_co2["emissao"].sum(), co2["emissao"].sum()), "CO2 alterado na junção"
    assert np.allclose(so_co2["emissao"], so_co2["emissao_co2e"]), "CO2e diferente de CO2"

    if salvar:
        config.DADOS_PROCESSADOS.mkdir(parents=True, exist_ok=True)
        co2.to_parquet(config.BASE_CO2, engine="pyarrow", compression="snappy", index=False)
        ghg.to_parquet(config.BASE_GHG, engine="pyarrow", compression="snappy", index=False)
    return co2, ghg


if __name__ == "__main__":
    co2, ghg = gerar_bases()
    print(f"Base CO2: {co2.shape} → {config.BASE_CO2.relative_to(config.RAIZ)}")
    print(f"Base GHG: {ghg.shape} → {config.BASE_GHG.relative_to(config.RAIZ)}")
    print("Séries (substância × tipo × categoria):",
          ghg.groupby(["substancia", "tipo", "codigo_ipcc"]).ngroups)
