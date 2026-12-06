# Série temporal de mortalidade e material particulado

## Dados e reprodução

- [SIM/DATASUS](https://dadosabertos.saude.gov.br/dataset/sim), Mortalidade Geral, arquivos nacionais anuais em CSV compactado de 2019 a 2024. Salvar cada arquivo como SIM_AAAA.zip. O código seleciona o município de residência 3118007 (ou o código de seis dígitos 311800), óbitos não fetais, data de ocorrência e causa básica. São desfechos as causas não externas (A–R e U) e o conjunto circulatório e respiratório (I e J).
- Monitoramento observado. O CSV diário contém data, identificador da estação, poluente, concentração e validade do dia. Utiliza Basílica, Lobo Leite e Matriz, com ajuste do nível de cada estação por dias comuns e média diária de pelo menos duas estações. A temperatura e a umidade relativas provêm da série horária previamente tratada da estação Casa de Pedra, com Lobo Leite como alternativa. As lacunas são preservadas.
- O código fica em `codigo/avaliar_mortalidade_particulas.py`. Caminhos do projeto podem ser configurados no arquivo habitual ou por `--sim-dir`, `--exposicao`, `--meteorologia` e `--saida`. O arquivo meteorológico é o cache consolidado de `codigo/monitoramento_mma.py`, com `datetime`, `station_id`, `T` e `UR`. O argumento `--serie-local` prepara a série ligada para auditoria interna.
- Dependências do módulo em `codigo/requirements-saude.txt`. O script gera a tabela de modelos, a síntese anual, a figura vetorial e a auditoria com as assinaturas das entradas. O visualizador recebe somente tabelas agregadas e a figura.

```bash
python -m pip install -r codigo/requirements-saude.txt
python codigo/avaliar_mortalidade_particulas.py --sim-dir DIRETORIO_SIM --exposicao SERIE_DIARIA_REDE.csv --meteorologia HORAS_REDE.pkl.gz --saida DIRETORIO_DE_RESULTADOS
```

## Especificação e leitura

A regressão de Poisson com ligação log usa ajuste de dispersão por Pearson com piso de um. A exposição de referência é a média do poluente no dia do óbito e no anterior, expressa por incremento de 10 µg/m³. A tendência e a sazonalidade são controladas por splines cúbicos naturais de seis graus de liberdade por ano, além do ajuste por dia da semana. As curvas para temperatura e umidade usam as médias do dia de ocorrência e dos três dias anteriores. Cada poluente é ajustado separadamente.

A tabela de resultados contém a razão de risco (RR), seus intervalos de confiança de 95%, o número de dias e de óbitos no ajuste, a dispersão de Pearson, a proporção de zeros observada e esperada pelo modelo Poisson e a autocorrelação residual de um e sete dias. Para os GLMs, inclui também intervalos robustos via covariância HAC de calendário, com ponderação de Bartlett até sete dias. Os testes examinam tendências temporais com quatro e oito graus de liberdade por ano, três janelas de exposição, mesmas datas para a comparação de janelas, estações e exclusão de 2020–2022. O Poisson condicional compara dias do mesmo dia da semana no mesmo mês e ano e constitui uma checagem independente da suavização temporal.

No ajuste principal por causas não externas, o RR foi 1,031 (IC 95% 0,975–1,091) para MP10 e 1,050 (0,905–1,218) para MP2,5. Os intervalos incluem 1 para ambos. A sensibilidade de MP2,5 à janela de exposição reforça o uso exploratório da estimativa local. A análise de curto prazo permanece separada dos cenários crônicos da Resolução Conama nº 506/2024.

## Referências metodológicas

- Silva, I. [Modelos de regressão: do GLM ao GAM](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson5). Material didático.
- Bhaskaran et al. (2013). [Time series regression studies in environmental epidemiology](https://doi.org/10.1093/ije/dyt092).
- Armstrong, Gasparrini e Tobias (2014). [Conditional Poisson models](https://doi.org/10.1186/1471-2288-14-122).
- Gasparrini, Armstrong e Kenward (2010). [Distributed lag non-linear models](https://doi.org/10.1002/sim.3940).
- Gouveia e Fletcher (2000). [Time series analysis of air pollution and mortality](https://doi.org/10.1136/jech.54.10.750).
- Liu et al. (2019). [Ambient particulate air pollution and daily mortality in 652 cities](https://doi.org/10.1056/NEJMoa1817364).
- Wood (2017). [Generalized additive models: an introduction with R](https://doi.org/10.1201/9781315370279).
- Rigby e Stasinopoulos (2005). [Generalized additive models for location, scale and shape](https://doi.org/10.1111/j.1467-9876.2005.00510.x).
- Dominici, Samet e Zeger (2000). [Combining evidence on air pollution and daily mortality from the 20 largest US cities](https://doi.org/10.1111/1467-985X.00170).

## Diagnósticos da regressão e validação

Execute `python codigo/diagnosticar_mortalidade_particulas.py --serie SERIE_DIARIA_LOCAL.csv --saida DIRETORIO_DIAGNOSTICOS` após gerar a série ligada com `avaliar_mortalidade_particulas.py --serie-local`. O script reaproveita o ajuste de referência. O Q–Q usa resíduos quantílicos aleatorizados e faixas pontuais de 95% de 199 simulações de Poisson com reestimação. A autocorrelação dos resíduos de Pearson usa os dias reais do calendário. Os gráficos incluem resíduos por faixa de valor ajustado, série histórica mensal no suporte dos modelos, frequências das contagens, histogramas e boxplots de exposição. A comparação com e sem MP nos anos reservados de 2022 a 2024 usa os mesmos dias de teste. Os resultados indicam ajuste global aceitável da distribuição de contagem e ganho preditivo pequeno e inconsistente. O uso é exploratório, com atenção à instabilidade das estimativas ao retirar o 1% de dias mais influentes.

- Dunn e Smyth (1996). [Randomized quantile residuals](https://doi.org/10.1080/10618600.1996.10474708).
