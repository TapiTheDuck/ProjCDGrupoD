"""Formatação da planilha do plano de experimentação (Excel)."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src import config

CINZA, CLARO, AMARELO = "595959", "D9D9D9", "FFF2CC"
FMT = {"MAPE": "0.00", "R2": "0.00", "MAE": "#,##0", "RMSE": "#,##0",
       "Emissão_2030": "#,##0.0", "Var_vs": r"\+0.0;\-0.0;0.0", "Média": "0.00", "Máximo": "0.00",
       "Treino até": "0.00", "2030 (Mt)": "#,##0.0"}

LEGENDA = [
    ("TÉCNICA", "Regressão linear (sklearn LinearRegression), ajustada separadamente em cada série mensal: "
                "CO₂ fóssil, CO₂ de biomassa, CH₄ e N₂O (CO₂e)."),
    ("VALIDAÇÃO CRUZADA", "TimeSeriesSplit com 3 folds e 72 meses de validação, dentro de 1970–2018: fold 1 "
                          "treino até 2000 / valida 2001–2006; fold 2 até 2006 / 2007–2012; fold 3 até 2012 / "
                          "2013–2018. Critério: menor MAPE médio (MAPE_CV)."),
    ("TESTE", "Ajuste até 2018 e avaliação uma única vez em 2019–2024 (72 meses, mesmo horizonte da projeção "
              "2025–2030)."),
    ("PROJEÇÃO", "Emissão_2030 vem do ajuste com 1970–2024."),
    ("ROBUSTEZ", "Mesmo modelo com o treino terminando em 2008, 2010, ..., 2018 e previsão dos 72 meses "
                 "seguintes. Vitórias = nº de cortes em que o experimento teve o menor MAPE da série."),
    (None, None),
    ("HIPERPARÂMETROS — cópia 1", None),
    ("Grau_tendência", "0 (sem tendência) ou 1 (reta no tempo t, em décadas desde jan/1970)."),
    ("Janela (anos)", "5, 10, 15 ou toda a série (anos mais recentes usados no ajuste)."),
    ("Interação", "sim ou não: termo t×mês, que deixa a sazonalidade mudar ao longo do tempo (só com grau 1)."),
    ("Cenários", "A = grau 1 + toda a série; B = grau 1 + janela 5/10/15; C = grau 0 + janela 5/10/15. "
                 "Total: 11 combinações × 4 séries = 44 experimentos."),
    ("Seleção de variáveis", "Nenhuma: todas as candidatas (t, 11 dummies de mês, t×mês) entram no modelo."),
    (None, None),
    ("HIPERPARÂMETROS — cópias 2 e 3", None),
    ("k", "5, 10, 20, 40 ou all: nº de variáveis mantidas pelo seletor."),
    ("Janela (anos)", "10 ou toda a série."),
    ("Variáveis candidatas", "t, 11 dummies de mês, indicadora de cada origem da emissão (código IPCC + tipo "
                             "fóssil/bio) e t×origem. O modelo é ajustado no nível mês × origem e as previsões "
                             "são somadas para o total mensal."),
    ("Cópia 2", "SelectKBest (f_regression) dentro de um Pipeline, ajustado só no treino de cada fold. "
                "5 × 2 = 10 combinações × 4 séries = 40 experimentos."),
    ("Cópia 3", "StandardScaler + RFE (LinearRegression, elimina 20% das variáveis por rodada) + LinearRegression. "
                "40 experimentos."),
    (None, None),
    ("Linhas amarelas", "Experimento escolhido pela validação cruzada em cada série. Na cópia 1, é o cenário "
                        "central da projeção final."),
    ("Unidades", "MAE e RMSE em kt/mês (CH₄ e N₂O em kt CO₂e/mês); MAPE em %; Emissão_2030 em Mt/ano."),
    ("Fonte", "EDGAR 2025 (JRC), Brasil, mensal, 1970–2024. Gerado por src/experimentacao/gerar_plano.py."),
]

GRUPOS_C1 = [("Identificação", ["ID", "Série", "Cenário"]),
             ("Hiperparâmetros", ["Grau_tendência", "Janela (anos)", "Interação"]),
             ("Variáveis", ["Variáveis", "Seleção_de_variáveis", "Nº_variáveis", "Nº_parâmetros", "Fit_intercept"]),
             ("Validação cruzada (3 folds, 1970–2018)", ["MAPE_fold1", "MAPE_fold2", "MAPE_fold3", "MAPE_CV",
                                                         "Escolhido_CV"]),
             ("Teste 2019–2024 (ajuste até 2018)", ["MAE", "RMSE", "MAPE (%)", "R2_teste"]),
             ("Robustez (6 cortes)", ["MAPE_médio_6_cortes", "Vitórias"]),
             ("Projeção 2030 (ajuste até 2024)", ["Emissão_2030 (Mt)", "Var_vs_2024 (%)"])]
GRUPOS_SEL = [("Identificação", ["ID", "Série"]),
              ("Hiperparâmetros", ["k", "Janela (anos)"]),
              ("Variáveis", ["Seleção_de_variáveis", "Nº_candidatas", "Nº_variáveis", "Nº_parâmetros", "Tem_t",
                             "Nº_meses", "Nº_origem", "Fit_intercept"]),
              GRUPOS_C1[3], GRUPOS_C1[4], GRUPOS_C1[6],
              ("Variáveis selecionadas (ajuste até 2018)", ["Variáveis_selecionadas"])]


def _exibir(df):
    """Nomes das séries por extenso e sim/não no lugar de True/False."""
    df = df.copy()
    df["Série"] = df["Série"].map(config.TITULOS)
    for c in df.columns:
        if df[c].dtype == bool:
            df[c] = df[c].map({True: "sim", False: "não"})
    return df


def _formato(col):
    return next((f for chave, f in FMT.items() if str(col).startswith(chave) or chave in str(col)), "General")


def aba(wb, titulo, df, grupos=None, destacar=None):
    ws = wb.create_sheet(titulo)
    borda = Border(bottom=Side(style="thin", color="BFBFBF"))
    if grupos:
        cols = [c for _, cs in grupos for c in cs]
        col = 1
        for nome, cs in grupos:
            ws.cell(1, col, nome)
            if len(cs) > 1:
                ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=col + len(cs) - 1)
            col += len(cs)
        for c in ws[1]:
            c.fill, c.font = PatternFill("solid", fgColor=CINZA), Font(bold=True, color="FFFFFF")
            c.alignment = Alignment(horizontal="center")
        lin0 = 2
    else:
        cols, lin0 = list(df.columns), 1
    marcados = destacar if destacar is not None else pd.Series(False, index=df.index)
    df = _exibir(df)
    for j, c in enumerate(cols, 1):
        cel = ws.cell(lin0, j, str(c))
        cel.fill, cel.font = PatternFill("solid", fgColor=CLARO), Font(bold=True)
        cel.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = 40 if c == "Variáveis_selecionadas" else max(11, min(28, len(str(c)) + 2))
    for i, (ix, r) in enumerate(df[cols].iterrows(), lin0 + 1):
        for j, c in enumerate(cols, 1):
            v = r[c]
            cel = ws.cell(i, j, v.item() if hasattr(v, "item") else v)
            cel.number_format, cel.border = _formato(c), borda
            if marcados.loc[ix]:
                cel.fill = PatternFill("solid", fgColor=AMARELO)
    ws.freeze_panes = ws.cell(lin0 + 1, 3)
    return ws


def legenda(ws, titulo, linhas):
    """Aba de legenda: título e pares (termo, explicação)."""
    ws.title = "Legenda"
    ws["A1"] = titulo
    ws["A1"].font = Font(bold=True, size=13)
    for i, (a, b) in enumerate(linhas, 3):
        ws.cell(i, 1, a).font = Font(bold=True)
        ws.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 30, 110


def salvar_planilha(caminho, p1, p2, p3, rob1, rob3, comp):
    wb = Workbook()
    legenda(wb.active, "Plano de experimentação — Regressão linear (Grupo D)", LEGENDA)

    aba(wb, "RL cópia 1 - tempo e mês", p1, GRUPOS_C1, p1["Escolhido_CV"])
    aba(wb, "RL cópia 2 - SelectKBest", p2, GRUPOS_SEL, p2["Escolhido_CV"])
    aba(wb, "RL cópia 3 - RFE", p3, GRUPOS_SEL, p3["Escolhido_CV"])
    aba(wb, "Comparação das cópias", comp)
    r1 = rob1.rename(columns={a: f"Treino até {a}" for a in rob1.columns if isinstance(a, int)})
    r1 = r1.merge(p1[["ID", "Cenário", "Janela (anos)", "Interação"]], on="ID")
    aba(wb, "Robustez (6 cortes)", r1[["ID", "Série", "Cenário", "Janela (anos)", "Interação"] +
                                      [c for c in r1.columns if str(c).startswith("Treino")] + ["Média"]],
         destacar=r1["ID"].isin(p1.loc[p1["Escolhido_CV"], "ID"]))
    r3 = rob3.rename(columns={a: f"Treino até {a}" for a in rob3.columns if isinstance(a, int)})
    aba(wb, "Robustez RFE", r3, destacar=r3["Tipo"] == "Vencedor CV")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)
