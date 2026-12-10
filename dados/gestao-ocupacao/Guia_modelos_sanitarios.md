# Como interpretar os modelos de saúde

## Cenários de Andreão e Resolução Conama nº 506/2024

A redução contrafactual é a parte da concentração acima da meta de cada etapa. A fração potencialmente evitável é o complemento da razão de risco calculada para essa redução, com funções externas por poluente e desfecho. Ao aplicar essa fração à mortalidade basal de 2024, obtém-se uma estimativa de óbitos potencialmente evitáveis. O mapa anual de 4 km mostra a fração em trechos povoados e monitorados, enquanto a tabela de óbitos utiliza as zonas com exposição atribuída. As faixas propagam somente a incerteza do risco da literatura. Os cenários se sobrepõem e devem ser lidos separadamente. [Metas e estimativas](Cenarios_Andreao_Conama.csv) · [Protocolo](Protocolo_Andreao_Conama.md)

## GLM Poisson e GAM

O modelo linear generalizado (GLM) de Poisson relaciona a contagem média de óbitos à concentração e às covariáveis. A ligação log permite expressar o efeito como razão de contagens esperadas. O ajuste de referência usa curvas com flexibilidade fixada para o tempo e a meteorologia. O modelo aditivo generalizado (GAM) estima a suavidade do ciclo anual e das variáveis meteorológicas com penalidades. A exposição entra linearmente em ambos. Nos gráficos mensais, as linhas comparam as médias nos mesmos dias observados. [Método e roteiro de Silva](Metodo_serie_temporal.md)

## Poisson e binomial negativa

A binomial negativa inclui uma dispersão adicional, com variância condicional μ + αμ². Quando α se aproxima de zero, o ajuste se aproxima do Poisson. O GLM binomial negativo encontrou dificuldades de convergência. Os GAMs binomiais negativos foram próximos aos GAMs Poisson, sem evidência de ganho estável que justifique complexidade adicional nesta série. [Ajustes e avisos](Comparacao_modelos_ajuste.csv)

## Evidência, ajuste e validação

Entre 2018 e 2025, para causas não externas, o RR de referência foi 1,063 para MP₁₀ e 1,077 para MP₂,₅ por incremento de 10 µg/m³. O intervalo robusto de MP₁₀ ficou acima de 1, mas passou a incluir 1 com a exclusão de 2025, cuja base do SIM é preliminar. A retirada temporária dos dias mais influentes atenuou o sinal nos dois poluentes. A validação avalia anos separados, de 2022 a 2025, usando as concentrações e a meteorologia já observadas nos dias de teste. O GAM Poisson teve AIC menor em toda a série, mas o desvio médio melhorou em 2024 e aumentou ligeiramente nos outros três anos. A contribuição de incluir o material particulado ao desvio médio variou entre −1,25% e +1,27% nas oito comparações. Use os diagnósticos para verificar se as contagens estão bem descritas e a análise de sensibilidade para interpretar o coeficiente de exposição. [Validação por ano](Comparacao_modelos_validacao.csv) · [Ganho ao incluir exposição](validacao_temporal.csv) · [Diagnósticos](resumo_diagnosticos.csv)

## Dados do SIM e escopo do EasySUS

Os dados de mortalidade foram extraídos diretamente do SIM/DATASUS. O EasySUS foi desenvolvido para internações do SIH/SUS e os arquivos da versão 1.0.0 têm acesso restrito. A análise de mortalidade adota a sequência didática de exploração, contagem, visualização e regressão proposta por Silva. Internações exigem data de admissão, código do diagnóstico principal, município de residência e tratamento das autorizações de continuidade. [Módulo EasySUS](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson0) · [Roteiro completo](Metodo_serie_temporal.md)
