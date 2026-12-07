# Como funciona a avaliação sanitária de Congonhas

Este guia acompanha a leitura da dissertação. A avaliação tem duas perguntas. A primeira estima o que poderia mudar na mortalidade se as concentrações observadas fossem reduzidas às metas de qualidade do ar. A segunda investiga se os dias mais poluídos estiveram associados a mais óbitos de residentes no próprio município. As duas usam dados observados de exposição. A simulação de dispersão do AERMOD tem outra função no estudo, que é caracterizar os campos de concentração, as contribuições das fontes e as possíveis mudanças no território.

## 1. Cenário de redução da exposição

A abordagem de Andreão et al. aplica uma função concentração–resposta obtida em estudos epidemiológicos e combina a redução hipotética de exposição com a mortalidade basal local. No caso de Congonhas, a operação foi feita para cada uma das cinco etapas da Resolução Conama nº 506/2024. A concentração de um recorte que já fica abaixo da meta continua com o valor observado. Se a concentração fica acima da meta, a diferença entre o valor observado e a meta é usada para calcular a fração potencialmente evitável. [Andreão et al. (2020)](https://doi.org/10.1016/j.jenvman.2020.110840) · [Resolução Conama nº 506/2024](https://conama.mma.gov.br/?id=827&option=com_sisconama&task=arquivo.download)

A forma geral é **F = 1 − exp(−β × ΔC)**. Nessa expressão, ΔC é a redução de concentração e β é ln(RR) dividido pelo incremento de concentração usado no estudo original. Por exemplo, com RR = 1,08 por 10 µg/m³ e uma redução de 10 µg/m³, a fração estimada é cerca de 7,4% dos óbitos basais do desfecho e da população correspondentes. Para chegar à contagem de um cenário, aplica-se a fração às frequências basais no suporte considerado e somam-se as parcelas. A frequência basal representa a ocorrência registrada no ano de referência. [Andreão et al. (2020)](https://doi.org/10.1016/j.jenvman.2020.110840)

| Aplicação | Risco relativo por 10 µg/m³ (IC 95% da fonte) | Desfecho considerado |
|---|---:|---|
| MP₁₀ anual | 1,04 (1,03–1,06) | Causas não externas em residentes de 30 anos ou mais. [Chen e Hoek (2020)](https://doi.org/10.1016/j.envint.2020.105974) |
| MP₂,₅ anual | 1,08 (1,06–1,11) | Todas as causas em residentes de 30 anos ou mais. [Pope et al. (2020)](https://doi.org/10.1016/j.envres.2019.108924) |
| MP₁₀ de 24 h | 1,0044 (1,0039–1,0050) | Causas não externas em residentes de todas as idades. [Liu et al. (2019)](https://doi.org/10.1056/NEJMoa1817364) |
| MP₂,₅ de 24 h | 1,0068 (1,0059–1,0077) | Causas não externas em residentes de todas as idades. [Liu et al. (2019)](https://doi.org/10.1056/NEJMoa1817364) |

### Como ler o mapa anual e a tabela municipal

A exposição anual usa o triênio observado de 2023–2025. Nos mapas, a análise fica no trecho das zonas com população estimada que está a até 4 km de uma estação elegível para o poluente. São 131 zonas com 68,0 km² de área recortada para MP₁₀ e 127 zonas com 45,5 km² para MP₂,₅. No padrão final, as frações máximas foram 15,74% e 6,77%, respectivamente. As áreas sem cobertura elegível ficam sem a escala de fração. O raio define uma aproximação de cobertura e a concentração aplicada é a que o procedimento atribuiu à zona.

O cálculo da contagem anual usa a mortalidade de residentes do Sistema de Informações sobre Mortalidade (SIM) em 2024 e a população de 30 anos ou mais com exposição atribuída. A população municipal de 2024 foi repartida com a estrutura demográfica do Censo 2022 e foi assumida uma taxa basal municipal comum dentro da faixa etária e do desfecho. O mapa de 4 km espacializa a **fração** sem redistribuir os óbitos da tabela pelos trechos coloridos. [SIM/DATASUS](https://dadosabertos.saude.gov.br/dataset/sim) · [Estimativas de população do IBGE](https://sidra.ibge.gov.br/tabela/6579)

Na aplicação de 24 h, o teto da etapa é aplicado à concentração diária de 2024. A redução usada na função é a média do dia e do anterior, calculada apenas quando os dois valores existem. A frequência basal é a média diária dos óbitos não externos do ano. As duas durações respondem a hipóteses diferentes.

| Padrão final | Óbitos potencialmente evitáveis | Faixa ao variar apenas o RR |
|---|---:|---:|
| MP₁₀ anual | 22,98 | 17,50–33,46 |
| MP₂,₅ anual | 16,09 | 12,26–21,60 |
| MP₁₀ de 24 h | 1,97 | 1,75–2,24 |
| MP₂,₅ de 24 h | 0,84 | 0,73–0,95 |

Esses números representam a diferença esperada nas hipóteses simuladas. Valores fracionários decorrem do cálculo de expectativa. As faixas refletem apenas a incerteza do risco relativo da literatura. A representatividade da rede, a estimativa espacial da população e a transferência do risco entre populações acrescentam outras incertezas. As etapas, poluentes e durações podem envolver os mesmos óbitos e devem ser lidos individualmente. [Tabela dos 20 cenários](Cenarios_Andreao_Conama.csv)

## 2. Regressão local dos óbitos diários

A unidade é o dia no município. A base reúne os óbitos não fetais de residentes de 2019–2024, inclusive quando ocorreram fora de Congonhas. O desfecho principal é a contagem de causas não externas e o secundário reúne causas circulatórias e respiratórias. A exposição de referência combina Basílica, Lobo Leite e Matriz quando há pelo menos duas séries válidas, após ajuste de nível com os dias comuns. Entra a média do material particulado do dia do óbito e do dia anterior. A temperatura e a umidade relativa correspondem à média do dia de ocorrência e dos três anteriores, principalmente a partir de Casa de Pedra. A análise preserva os dias sem exposição suficiente como lacunas. [Método e preparação da base](Metodo_serie_temporal.md)

### Modelo linear generalizado de Poisson

O modelo linear generalizado (GLM) de Poisson estima a contagem média esperada em cada dia. Sua ligação log faz com que as covariáveis atuem multiplicativamente sobre essa média. A tendência temporal, a temperatura e a umidade entram com curvas cúbicas naturais, que permitem respostas curvadas. A flexibilidade tem valores predefinidos. O dia da semana entra como categoria e o efeito do poluente é linear na escala logarítmica. O ajuste de Pearson multiplica apenas os erros-padrão quando a dispersão estimada passa de um. Também foram calculados intervalos robustos à heterocedasticidade e à autocorrelação de calendário até sete dias. [Bhaskaran et al. (2013)](https://doi.org/10.1093/ije/dyt092)

O risco relativo (RR) é a razão entre as contagens diárias esperadas para níveis que diferem em 10 µg/m³, mantendo as covariáveis do modelo. RR = 1,05 corresponde a 5% a mais na contagem média estimada. Um intervalo de confiança que inclui 1 é compatível com efeitos em ambas as direções na precisão disponível.

| Poluente e desfecho | Dias | Óbitos | RR por 10 µg/m³ | IC 95% |
|---|---:|---:|---:|---:|
| MP₁₀, causas não externas | 1.789 | 1.623 | 1,031 | 0,975–1,091 |
| MP₂,₅, causas não externas | 1.750 | 1.617 | 1,050 | 0,905–1,218 |
| MP₁₀, circulatórias e respiratórias | 1.789 | 642 | 1,045 | 0,955–1,143 |
| MP₂,₅, circulatórias e respiratórias | 1.750 | 642 | 1,152 | 0,916–1,450 |

Os quatro intervalos incluem 1. A amplitude é maior em MP₂,₅ e no desfecho secundário. A análise descreve associação em nível municipal. Seus coeficientes permanecem separados dos riscos publicados usados na avaliação de cenários.

### Poisson condicional e testes de sensibilidade

O Poisson condicional compara dias do mesmo ano, mês e dia da semana. Por exemplo, uma segunda-feira de maio entra no mesmo grupo que as demais segundas-feiras de maio daquele ano. A comparação dentro de grupos ajuda a controlar a sazonalidade e a tendência sem depender da curva temporal principal. Entraram estratos com pelo menos dois dias completos e algum óbito. No desfecho principal, os RR foram 1,033 (0,968–1,103) para MP₁₀ e 1,001 (0,841–1,193) para MP₂,₅. [Armstrong, Gasparrini e Tobias (2014)](https://doi.org/10.1186/1471-2288-14-122)

Os testes alteraram a flexibilidade temporal, a janela de exposição, a composição da rede, a origem das variáveis meteorológicas e o recorte sem 2020–2022. Em MP₂,₅, quando se comparam as duas janelas exatamente nos mesmos 1.695 dias, o RR passou de 1,010 para 0,905 ao ampliar de dois para quatro dias. Ao retirar temporariamente os 18 dias mais influentes de cada poluente, os RR passaram de 1,031 para 1,008 e de 1,050 para 1,005. Os resultados são sensíveis à escolha da janela e a dias de alta influência. Esses dias permanecem no ajuste de referência.

### Como ler os diagnósticos

| Diagnóstico | O que ele pergunta | Resultado em Congonhas |
|---|---|---|
| Dispersão de Pearson | A variabilidade residual excede a esperada para a contagem? | 0,98 para MP₁₀ e 0,97 para MP₂,₅ no desfecho principal. |
| Frequência de zeros | Os dias sem óbitos são muito mais comuns que o esperado? | 40,5% e 39,5% observados. O Poisson esperava 41,2% e 40,5%. |
| Gráfico Q–Q | Os resíduos quantílicos seguem aproximadamente a distribuição de referência? | Teste global simulado de 0,81 e 0,44. Os envelopes foram obtidos com 199 séries simuladas com reestimação. |
| Autocorrelação | Os erros estão associados entre dias separados pela mesma defasagem? | Máximas absolutas de 0,056 e 0,065 até 30 dias. |
| Série histórica e distribuição | O modelo acompanha a evolução mensal e a frequência de contagens? Mudou a faixa de exposição? | A série compara os mesmos dias do ajuste. Histogramas e boxplots permitem identificar distribuição, extremos e mudanças de cobertura. |
| Distância de Cook | Poucos dias mudam substancialmente a estimativa? | O RR aproxima-se de 1 quando se retira o 1% mais influente, em ambos os poluentes. |

O Q–Q e a dispersão favorecem o uso de Poisson para descrever a distribuição das contagens. Esses testes avaliam os resíduos e sozinhos não determinam se o coeficiente de material particulado é estável. [Dunn e Smyth (1996)](https://doi.org/10.1080/10618600.1996.10474708) · [Gráficos no visualizador](https://ricardosqzz.github.io/dissertacao-congonhas/visualizador/#mode=saude&period=serie&product=residuos)

## 3. O que mudou ao testar os modelos da Iara

O exemplo didático da Iara cria uma série mensal simulada com sazonalidade e sobredispersão. Ele compara um GLM Poisson, um GLM binomial negativo e um modelo aditivo generalizado (GAM) binomial negativo. Repetimos essa lógica na série **diária e observada** de Congonhas, incluindo também o GAM Poisson para verificar separadamente o efeito de usar suavização penalizada. Todos os candidatos de cada poluente usaram os mesmos dias e a mesma janela de exposição. Os ajustes foram feitos em R com MASS, splines e mgcv. [Módulo de regressão da Iara](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson5)

A binomial negativa permite que a variância cresça mais do que a média, pela expressão μ + αμ². Quando α se aproxima de zero, o modelo se aproxima de Poisson. O GLM binomial negativo retornou estimativas no limite, com avisos de convergência e falhas em alguns anos de treino. O GAM binomial negativo convergiu, mas estimou α muito próximo de zero e teve desempenho praticamente igual ao GAM Poisson. Nesta série, os dados oferecem pouca evidência para modelar sobredispersão adicional. [Resultados dos ajustes](Comparacao_modelos_ajuste.csv)

O GAM escolhe a suavidade das curvas por meio de penalidades, estimadas por máxima verossimilhança restrita (REML). Na comparação, o ciclo anual teve uma curva periódica, e os termos de temperatura e umidade foram estimados suavemente. O componente de concentração foi mantido linear. O critério de informação de Akaike (AIC) diminuiu de 4.487,82 para 4.475,75 em MP₁₀ e de 4.418,25 para 4.409,03 em MP₂,₅ com o GAM Poisson. A verificação da dimensão das bases suaves não indicou necessidade de ampliá-las. O AIC avalia ajuste e complexidade no conjunto analisado. A capacidade de prever em anos reservados foi verificada separadamente. [Wood (2011)](https://doi.org/10.1111/j.1467-9868.2010.00749.x) · [Diagnóstico das curvas](Comparacao_modelos_GAM_diagnostico.csv)

| Mudança do desvio médio do GAM Poisson em relação ao GLM Poisson | 2022 | 2023 | 2024 |
|---|---:|---:|---:|
| MP₁₀ | −1,23% | +0,01% | −1,48% |
| MP₂,₅ | −0,66% | +0,17% | −1,62% |

Valores negativos indicam redução do erro. O teste usa anos anteriores ao teste para ajustar os modelos, com as concentrações e a meteorologia já observadas nos dias avaliados. A melhora é pequena, com resultados mistos em 2023. Em outro teste independente, compararam-se modelos de Poisson com e sem concentração. Incluir material particulado aumentou o desvio em 2024 nos dois poluentes. Em 2022 e 2023 os resultados variaram. O conjunto de evidências sustenta o uso exploratório, com utilidade preditiva ainda incerta. [Validação das famílias](Comparacao_modelos_validacao.csv) · [Teste com e sem material particulado](validacao_temporal.csv)

O GAM Poisson estimou RR de 1,122 (1,001–1,257) para MP₂,₅. O GLM auxiliar com harmônicos também produziu uma associação positiva, com RR de 1,156 (1,018–1,312). Ambos mudam o controle da tendência em relação ao ajuste principal. O intervalo do GAM fica muito próximo de 1 e a associação se reduz ao alterar a janela, ao limitar a influência de alguns dias ou ao usar Poisson condicional. Esses resultados foram mantidos como sensibilidade. A evidência local ainda é insuficiente para substituir a função de risco externa.

## 4. Outros modelos que poderiam ser aplicados

- **GAMLSS** estima como covariáveis mudam a localização, a escala e, quando a distribuição tem esses parâmetros, a forma. As contagens de Congonhas apresentaram dispersão próxima de Poisson e quantidade de zeros compatível com a distribuição. Um modelo com mais parâmetros distributivos precisaria justificar qual problema resolveria e demonstrar ganho fora do ajuste. O GAMLSS não foi ajustado nesta etapa. [Rigby e Stasinopoulos (2005)](https://doi.org/10.1111/j.1467-9876.2005.00510.x)
- **Modelo não linear de defasagens distribuídas** permite estimar ao mesmo tempo a curva de exposição e a evolução da resposta ao longo dos dias posteriores. Os testes de médias móveis feitos aqui localizam a sensibilidade à janela e não estimam a resposta de cada dia de defasagem. Uma ampliação da série ou um desenho multicêntrico ajudaria a estimar essa estrutura. [Gasparrini, Armstrong e Kenward (2010)](https://doi.org/10.1002/sim.3940)
- **Modelo hierárquico bayesiano** poderia combinar municípios comparáveis e reduzir a instabilidade dos coeficientes locais mediante compartilhamento parcial de informação. A precisão em uma análise de Congonhas isolada também refletiria as hipóteses prévias escolhidas. Essa opção ficou como extensão metodológica. [Dominici, Samet e Zeger (2000)](https://doi.org/10.1111/1467-985X.00170)

O EasySUS corresponde à extração e ao tratamento de dados hospitalares. A regressão apresentada usa óbitos de residentes do SIM/DATASUS. Para aplicar os mesmos modelos a internações, seria necessário obter a data de admissão, o diagnóstico e o município de residência do Sistema de Informações Hospitalares do SUS, auditar as AIHs de continuidade e montar um calendário diário compatível com o monitoramento. [Módulo EasySUS da Iara](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson0)

## 5. O que se pode concluir

O GLM de Poisson com curvas de flexibilidade fixada é uma representação adequada das contagens diárias no período. O GAM Poisson mostrou a melhor combinação de ajuste e desempenho retrospectivo entre as famílias comparadas, com vantagem pequena e variável entre anos. A associação de curto prazo com material particulado permaneceu sensível aos dias, à defasagem e à especificação. Por isso, o modelo principal continua como diagnóstico exploratório. A estimativa de benefícios por etapa da Conama continua ancorada nas funções da literatura e no suporte observado. O resultado é útil para discutir a magnitude potencial dos benefícios sem atribuir óbitos individuais ou a empresas específicas.


[Script de comparação em R](../../ferramentas/analises/comparar_modelos_sanitarios.R) · [Tabela das quatro regressões de referência e testes de sensibilidade](regressao_mortalidade.csv).
