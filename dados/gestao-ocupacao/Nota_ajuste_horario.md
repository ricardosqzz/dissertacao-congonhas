# Ajuste temporal das emissões em Congonhas

## Base e unidade de comparação

A referência são as concentrações horárias de MP₁₀ e MP₂,₅ calculadas pelo AERMOD 26135 em 2021–2023. Os POST de grupo descrevem as concentrações modeladas no receptor que coincide com a estação. As médias observadas e de ALL são calculadas sobre horas pareadas para a mesma estação. Os perfis do grupo completo usam as médias do triênio disponíveis no projeto e são identificados no gráfico. A comparação de forma usa o ano de 2023 quando há pares nesse ano. A convenção em avaliação trata os registros da rede como UTC e os compara à hora local do modelo (UTC−3). A rede ainda precisa confirmar a convenção e o início ou fim do intervalo.

## Relação entre grupos e estações

A proximidade é medida da estação à geometria de fonte mais próxima no grupo. A contribuição que entra no ajuste é a concentração horária do POST das fontes elegíveis. O AERMOD incorpora a meteorologia e o terreno existentes ao calcular essa relação entre fonte e receptor. Uma estação próxima pode receber pouca contribuição em determinadas horas, por exemplo quando fica a barlavento. A observação inclui a mistura de fontes e condições de dispersão. Por isso, a distância ajuda a investigar as curvas e a escolher registros operacionais para conferir, enquanto o ajuste usa a resposta modelada de todas as estações com série pareada. A estimativa representa uma hipótese sobre a distribuição da emissão no tempo. A interpretação como rotina de uma instalação exige documentação da atividade, medições de emissão ou um traçador com identificação da fonte.

## Experimento de duas faixas

O teste preserva a massa diária de cada fonte elegível. Para 22 h a 05 h aplica-se o fator 1 + δ. Para 06 h a 21 h aplica-se 1 − δ/2. Com oito e dezesseis horas, a soma dos 24 fatores é 24. O parâmetro fica entre −0,75 e 0,25 e é estimado por mínimos quadrados com penalização quadrática para evitar grandes desvios desnecessários em relação à entrada original. O ajuste considera fontes de área, volume e linhas de taxa constante de grupos exclusivos. As 252 fontes com HOUREMIS, as fontes com perfil preexistente e as chaminés contínuas continuam na contribuição de ALL. AEX e subgrupos sobrepostos aparecem no diagnóstico, com suas relações de composição preservadas.

Um grupo entra no ajuste quando contribui com pelo menos 1% da média de ALL em alguma estação e tem ali pelo menos 180 horas com contribuição positiva durante o período de treino. O corte é uma regra de triagem para esta análise. Em cada estação, dividem-se as concentrações observadas e calculadas pelas médias próprias do período de treino e equilibram-se as estações pelo número de pares. As penalizações candidatas são avaliadas com ajuste em 2021 e teste em 2022. O ajuste final usa 2021–2022 e é avaliado em 2023. O visualizador informa o RMSE e o viés na unidade original, além do erro da forma normalizada. O critério de avanço exige redução do RMSE de forma à noite sem aumento no conjunto das horas, com base na média entre estações.

## Do ajuste nas estações à grade territorial

A recomposição usa a soma horária das contribuições de fontes primárias sob a mesma meteorologia e configuração de dispersão. A entrada ajustada nos receptores das estações permite conferir a recomposição dentro do AERMOD usando EMISFACT HROFDY. A reprodução da série de ALL com os fatores unitários é conferida contra o POST original antes de estimar os fatores. Uma melhora de forma merece leitura conjunta com o viés absoluto, as horas diurnas e casos em que houve piora. A publicação de mapas ajustados depende da nova simulação de toda a grade, seguida da reconstrução dos indicadores e classificações territoriais. Erros de ventilação, estabilidade noturna, altura de mistura, fundo regional e magnitude do inventário podem produzir erros parecidos com os de um perfil de emissão.

## Resultado verificado do teste preliminar

O núcleo urbano e as vias urbanas tinham POST originais com composição integralmente elegível e sinal mínimo nos dois poluentes. As três parcelas urbanas fecharam com a série de Urbano total. O núcleo e as vias tiveram fatores noturnos de 0,465 e 0,250 em MP₁₀ e de 0,667 e 0,304 em MP₂,₅. Os agregados de desempenho usam a média do RMSE nas estações com pares em 2023. O erro noturno diminuiu em 34,1% para MP₁₀ e 14,6% para MP₂,₅. O erro de dia aumentou em 19,5% e 8,7%. O ajuste de MP₁₀ nas vias alcançou o limite inferior, o que reforça o caráter exploratório desse coeficiente.

O teste de 1 e 2 de janeiro de 2021 reproduziu a recomposição no AERMOD 26135. A diferença máxima ficou abaixo de 0,000011 µg/m³ em 134 pares de MP₁₀ e 86 de MP₂,₅. O teste verifica os fatores e a montagem da entrada. A comparação de desempenho com observações continua sendo a de 2023. Na sequência, a simulação nas estações permitiu separar as contribuições elegíveis de empreendimentos industriais.

## Resultado do teste com os grupos separados nas estações

A execução reduzida com fatores unitários reproduziu o POST original de ALL com diferenças máximas de 0,00011 µg/m³ em MP₁₀ e 0,00004 µg/m³ em MP₂,₅, em 162.246 e 93.406 horas-estação pareadas. O ajuste com a separação de fontes elegíveis produziu fatores de teste para 11 grupos em MP₁₀ e oito em MP₂,₅. O teste fora da amostra corresponde a 2023.

| Média do RMSE nas estações (µg/m³) | MP₁₀ base | MP₁₀ teste | MP₂,₅ base | MP₂,₅ teste |
| --- | ---: | ---: | ---: | ---: |
| Todas as horas | 500,2 | 379,6 | 205,2 | 163,4 |
| Noite | 758,5 | 351,3 | 301,5 | 148,7 |
| Dia | 309,4 | 391,7 | 135,5 | 169,7 |

A avaliação acima usa a recomposição horária nas estações. O aumento do erro diurno limita a adoção dos fatores e o mapa territorial permanece baseado no cenário original.

## Referências

- Carslaw e Beevers (2013). Interpretação de concentrações, direção e velocidade do vento para investigar fontes. [Environmental Modelling & Software](https://kclpure.kcl.ac.uk/portal/en/publications/characterising-and-understanding-emission-sources-using-bivariate/).
- Guevara et al. (2021). Perfis temporais específicos por setor e por poluente e sua aplicação a inventários. [Earth System Science Data](https://doi.org/10.5194/essd-13-367-2021).
- Guevara et al. (2025). Sensibilidade aos perfis temporais e dificuldade de separar o efeito da emissão de erros da camada limite. [Atmospheric Chemistry and Physics](https://acp.copernicus.org/articles/25/13245/2025/).
- Luhar et al. (2020). Exemplo de inversão apoiada na relação fonte–receptor horária. O trabalho usa metano e fundamenta o desenho da comparação temporal, com aplicação distinta da de Congonhas. [Atmospheric Chemistry and Physics](https://doi.org/10.5194/acp-20-15487-2020).
- US EPA. Documentação do AERMOD e dos fatores EMISFACT HROFDY. [Preferred and Recommended Air Quality Dispersion Models](https://www.epa.gov/scram/air-quality-dispersion-modeling-preferred-and-recommended-models).
