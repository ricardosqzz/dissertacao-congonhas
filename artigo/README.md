# Artigo CMAS

Texto integral corrente, com MP10 e MP2,5. Editar os arquivos de `secoes/` e o resumo em `index.qmd`. O Word é gerado em um único arquivo, com fonte Arial 12, entrelinha dupla e numeração contínua de linhas. As cinco figuras vetoriais estão incorporadas ao HTML e ao Word. Os originais em inglês estão em `figuras/` e a síntese numérica está em `../dados/gestao-ocupacao/Sintese_territorial.json`. A submissão final depende da revisão científica e das instruções do periódico.

```text
quarto render --to html --output-dir _book/html
quarto render --to docx --output-dir _book/word
python ../ferramentas/ajustar_word.py _book/word/Artigo_CMAS_Congonhas.docx --artigo
```

O título do artigo pode diferir do título oficialmente registrado para o pôster. A lista de autores da versão corrente, inclusive Leila, foi preservada.

## Conferência das análises

Para gerar apenas os textos e as figuras já incluídas, execute `python ferramentas/gerar.py` na raiz do repositório. As etapas abaixo servem para recalcular a síntese e redesenhar as figuras quando a base externa estiver disponível. A variável `CONGONHAS_PROJECT_ROOT` deve apontar para a pasta que contém a modelagem, os pares das estações e as camadas geográficas. Substitua o caminho pelo diretório local.

```powershell
$env:CONGONHAS_PROJECT_ROOT = "E:/projeto"
python codigo/sintese_orientacao.py --raiz $env:CONGONHAS_PROJECT_ROOT
python codigo/figuras_manuscrito.py --saida "$env:CONGONHAS_PROJECT_ROOT/output/16_revisao_pos_banca/artigo/figuras" --destino artigo/figuras
```

Em `dados/gestao-ocupacao/Sintese_territorial.json`, o campo `shares_total_pct` utiliza a concentração de todas as fontes como denominador. O campo `shares_urban_pct` usa somente o grupo urbano. Os três componentes urbanos já integram esse grupo. O intervalo `omit_one_range` mostra a variação da correlação de postos ao retirar uma estação por vez, mantendo as datas comuns. A chave `intersection` resume a sobreposição espacial das prioridades anuais. A população representa alocação censitária, sem contagem duplicada entre as frações.

## Comparação com o mesmo número de células

Na raiz do repositório, execute `python codigo/comparar_prioridades_artigo.py`. A rotina usa apenas a biblioteca padrão do Python e os arquivos `classificacao_celulas.csv` e `indicadores_anuais_artigo.csv` de `dados/gestao-ocupacao`. O resultado fica em `comparacao_prioridades_artigo.csv` na mesma pasta. Para atualizar os indicadores com as saídas locais, use `--origem CAMINHO/celulas_analise.csv` com o caminho completo, sem espaço entre o diretório e o nome do arquivo.

As linhas descrevem o quintil superior anual, o mesmo número de receptores de maior concentração e a seleção por densidade dentro do quintil. A área é dada em km², a concentração em µg/m³ e o percentual de moradores usa o quintil superior de cada fração como denominador. A participação urbana pondera por moradores e pela concentração total estimada. O teste compara locais elegíveis para investigação. A cobertura populacional depende da alocação censitária e os resultados das duas frações se sobrepõem.
