# Visualizador dos resultados

O percurso por objetivos liga cada resultado à pergunta que ele ajuda a responder. A sequência parte da qualidade do ar, passa pelas relações entre emissão e dispersão, identifica os grupos contribuintes e as regiões de gestão e chega à avaliação de exposição e saúde. Os atalhos de cada painel apontam para os resultados relacionados.

A avaliação apresenta três etapas. **Observado + modelado** contém os mapas de atendimento preparados para Seminários. **Modelagem-base** reúne os resultados territoriais com a meteorologia completa. **Ajuste horário** apresenta os perfis de referência, o teste por grupo emissor e a comparação fora do ajuste nas estações.

**Avaliação sanitária → Cenários Conama** reúne as estimativas agregadas e os cinco mapas anuais em zonas povoadas dentro dos raios de 4 km da rede elegível. Os controles de ampliação permitem ler a cartografia e abrir as versões para download. A rosa dos ventos altera a direção de origem nas análises direcionais. O seletor no cabeçalho muda o tema.

**Avaliação sanitária → Comparação de modelos** abre os painéis de ajuste e validação por poluente e família estatística. A validação usa anos reservados integralmente, e as combinações com convergência instável são sinalizadas. O guia de leitura descreve as métricas e o alcance das conclusões.

Para preparar a versão sem conexão, execute `python ferramentas/preparar_visualizador.py --zip Visualizador_Congonhas.zip`, extraia o ZIP e abra o índice. Os gráficos por estação usam médias agregadas e os diagnósticos usam estatísticas pareadas. As séries horárias originais de saúde e os arquivos integrais POST e EMI permanecem nas pastas de trabalho.

[Versão publicada](https://ricardosqzz.github.io/dissertacao-congonhas/visualizador/)
