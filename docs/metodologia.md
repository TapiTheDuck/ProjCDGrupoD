# Metodologia

Este documento reúne as explicações dos notebooks do projeto, na mesma ordem do código em `src/`. O código traz só comentários curtos; as justificativas ficam aqui.

## 1. Tratamento dos dados (`src/dados/tratamento.py`)

### Origem e recorte
As planilhas mensais do EDGAR 2025 (aba *IPCC 2006*) trazem as emissões de todos os países, por categoria IPCC e por ano, com uma coluna para cada mês. O tratamento mantém só o Brasil (`Country_code_A3 = BRA`) e remove as colunas que ficam constantes depois desse filtro (`IPCC_annex`, `C_group_IM24_sh`, `Country_code_A3`, `Name`).

### Perfilamento
Antes de qualquer transformação, o código confere que não há valores ausentes nos meses, emissões negativas nem séries com anos repetidos. Nas planilhas do Brasil, nenhuma dessas situações ocorre.

### Lacunas temporais
Várias séries (combinações de categoria, tipo e substância) não cobrem todo o período de 1970 a 2024. Essas lacunas não aparecem como valores ausentes, e sim como **anos que não existem na planilha**, o que indica que o EDGAR só registra uma categoria nos anos em que há emissão estimada. Por isso, o grupo interpretou a ausência de registro como **ausência de emissão** e preencheu esses anos com 0, em vez de interpolar ou usar a média, o que criaria emissões que possivelmente nunca ocorreram. Assim, todas as séries passam a ter exatamente 55 anos (660 meses). As linhas criadas ficam marcadas na coluna `linha_imputada`, para separar o dado original do preenchido.

### Formato longo
No formato original, cada linha é uma categoria em um ano, com os 12 meses em colunas. O tratamento transforma isso em uma linha por mês, com a coluna `data` no primeiro dia do mês. O código confere que o total de emissões não muda nessa transformação.

### CO₂ equivalente
Para comparar com a meta da NDC, expressa em CO₂ equivalente, o CH₄ e o N₂O são convertidos com o potencial de aquecimento global do AR5 (100 anos): CH₄ = 28 e N₂O = 265. O CO₂ (fóssil e de biomassa) tem peso 1. O código confere que o CO₂ não muda ao juntar os gases.

### Resultado
Duas bases em `dados/processados/`: a principal, com os quatro gases (64.680 linhas × 10 colunas), e a versão anterior, só com CO₂ (22.440 × 9), mantida como registro. As colunas estão descritas em `docs/dicionario_de_dados.md`.

### Limitações
Os gases fluorados e o uso da terra (LULUCF) não foram incluídos. O CO₂ de biomassa é modelado, mas não entra nas somas comparadas com a NDC. Os valores mensais do EDGAR são estimados a partir dos totais anuais com perfis de sazonalidade de cada setor, e não medidos mês a mês.

## 2. Séries usadas nos modelos (`src/dados/carregar.py`)
A base é agregada por mês em quatro séries: CO₂ fóssil, CO₂ de biomassa, CH₄ e N₂O (todas em kt CO₂e/mês), formando uma tabela de 660 meses × 4 séries. Não foi criada uma série de total de gases: cada gás tem comportamento próprio e é modelado separadamente. Para a vigilância setorial, a base também é agregada por categoria IPCC no escopo da NDC (660 × 35).

## 3. Regressão linear
*(etapa 2)*

## 4. Árvore de regressão e XGBoost
*(etapa 3)*

## 5. Comparação entre algoritmos
*(etapa 3)*

## 6. Projeção para 2030 e comparação com a NDC
*(etapa 4)*

## 7. Vigilância setorial
*(etapa 4)*
