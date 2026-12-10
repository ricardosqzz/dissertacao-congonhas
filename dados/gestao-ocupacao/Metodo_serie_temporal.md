# Série temporal de mortalidade em Congonhas, 2018–2025

## 1. Obtenção dos dados

O primeiro módulo de Silva apresenta o EasySUS, que extrai dados hospitalares do SIH/SUS. A versão 1.0.0 tem acesso restrito no Zenodo. Para o desfecho de mortalidade usaram-se os arquivos nacionais de mortalidade geral do SIM/DATASUS, baixados diretamente da fonte oficial e guardados localmente como SIM_AAAA.zip. A seleção usou município de residência 311800 ou 3118007, óbitos não fetais, data de ocorrência e causa básica. Os registros preliminares de 2025 entraram no ajuste principal e foram retirados em uma sensibilidade. [Módulo de obtenção](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson0) · [EasySUS](https://zenodo.org/records/22919968) · [SIM/DATASUS](https://dadosabertos.saude.gov.br/dataset/sim)

## 2. Exploração e cobertura

A série é diária, com 2.922 datas. Um dia sem óbito elegível recebe contagem zero. Um dia sem exposição ou meteorologia permanece com lacuna. Para o particulado, verificaram-se pelo menos 16 médias horárias válidas no dia e pelo menos metade dos dias válidos em cada quadrimestre para representar o ano de uma estação. A exposição municipal de análise combina pelo menos duas entre Basílica, Lobo Leite e Matriz, com diferenças de nível calibradas no período até 2021. Foi usada a média do dia corrente e do anterior. Temperatura e umidade de Casa de Pedra entram como média do dia e dos três dias antecedentes. Os anos reservados para validação são 2022–2025. [Módulo de exploração](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson1) · [Guia do MMA, seção 6.4 e Quadro 16](https://www.gov.br/mma/pt-br/centrais-de-conteudo/publicacoes/qualidade-ambiental-e-meio-ambiente-urbano/guia-tecnico-monitoramento-avaliacao-qualidade-do-ar-2026.pdf)

## 3. Estatística descritiva

Os produtos mostram número de dados válidos e ausentes, média, desvio-padrão, variância, mediana, quartis, P98, extremos e proporção de zeros para o calendário e para as amostras de cada poluente. No calendário, ocorreram 2.660 óbitos por causas não externas e 1.095 por causas circulatórias e respiratórias. As amostras de regressão tiveram 2.351 dias para MP₁₀ e 2.205 para MP₂,₅. [Módulo descritivo](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson2) · [Estatística descritiva](Saude_estatistica_descritiva.csv) · [Contagens anuais](mortalidade_serie_resumo_anual.csv)

## 4. Visualização

A figura exploratória separa totais mensais de mortalidade, concentração média e dias que entraram no modelo. A média mensal de concentração só é exibida com dois terços dos dias válidos. Histogramas e boxplots descrevem a distribuição dos dias analisados, e as séries observadas e ajustadas usam o mesmo suporte em cada poluente. [Módulo de visualização](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson3) · [Exploração](Saude_exploracao_2018_2025.pdf) · [Série de ajuste](Diagnostico_serie_historica.pdf)

## 5. Dados de contagem

No desfecho principal, média e variância diárias foram 0,91 e 0,93 no calendário completo. O Poisson reproduziu aproximadamente a proporção de dias com contagem zero. Foram avaliados Q–Q com resíduos quantílicos aleatorizados, autocorrelação pelo calendário, resíduos por valor ajustado e influência. A remoção temporária do 1% dos dias mais influentes reduziu o sinal para ambos os poluentes. As medidas são diagnósticas, e a remoção não foi usada para declarar observações inválidas. [Módulo de contagens](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson4) · [Resíduos](Diagnostico_residuos.pdf) · [Distribuições](Diagnostico_distribuicoes.pdf) · [Dunn e Smyth (1996)](https://doi.org/10.1080/10618600.1996.10474708)

## 6. Regressão e validação

O GLM Poisson de referência controlou tendência temporal, dia da semana, temperatura e umidade. O incremento de exposição foi de 10 µg/m³. No desfecho principal, os RR foram 1,063 (IC 95% robusto de 1,014 a 1,114) para MP₁₀ e 1,077 (0,945 a 1,226) para MP₂,₅. Excluindo 2025, os intervalos de ambos incluíram 1. A comparação complementar incluiu GLM e GAM com Poisson e binomial negativa. O GAM Poisson teve menor AIC, com ganho variável na validação temporal. Foram usados os mesmos dias e os anos de treino precederam cada ano de teste. [Módulo de regressão](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=lesson5) · [Associação e sensibilidades](regressao_mortalidade.csv) · [Validação das famílias](Comparacao_modelos_validacao.csv)

## 7. Leitura epidemiológica e referências

Os cenários de Andreão estimam benefícios condicionais sob as cinco metas da Conama. A regressão local mede associação de curto prazo e informa sua sensibilidade a escolhas analíticas. A discussão compara as duas escalas e considera como sazonalidade, composição da rede, disponibilidade de covariáveis e dias influentes limitam a interpretação. A reprodução usa os scripts de ajuste, diagnóstico e exploração no repositório. As tabelas disponibilizadas são agregadas, e a série diária ligada permanece no projeto local. [Referências de Silva](https://iaradasilva.github.io/materiais_estudo/dados/index.html?page=referencias) · [Bhaskaran et al. (2013)](https://doi.org/10.1093/ije/dyt092) · [Wood (2011)](https://doi.org/10.1111/j.1467-9868.2010.00749.x) · [Liu et al. (2019)](https://doi.org/10.1056/NEJMoa1817364) · [Cenários de Andreão](Protocolo_Andreao_Conama.md)
