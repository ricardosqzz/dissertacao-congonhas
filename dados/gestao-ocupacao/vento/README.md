# Meteorologia completa e setores de vento

Os arquivos descrevem os 1.008 receptores do domínio municipal na simulação de 2021 a 2023. A grade original contém 1.497 receptores. A orientação do vento indica a origem. L e O designam leste e oeste.

* **Geral.csv** reúne os percentis espaciais, o máximo e a mediana nas prioridades anuais, em µg/m³. Para 1 h e 24 h, cada receptor contribui com seu maior valor elegível. Para o anual, contribui com a média das três médias anuais.
* **Setores.csv** separa as horas com direção válida e os dias de vento persistente. A coluna n registra o número de horas ou dias. A coluna maximos conta os receptores cujo maior valor de todo o período ocorreu no setor. A mediana resume os máximos condicionais dos 1.008 pontos. As frequências de 1 h expressam a porcentagem de horas acima do P95 local, bruta, padronizada e padronizada nas prioridades anuais. Campos vazios indicam medida inaplicável.
* **Estratos.csv** traz as horas e os pesos usados na padronização. O peso é comum às direções em cada combinação de trimestre e intervalo horário.
* **Datas.csv** identifica quantos receptores tiveram, em cada data, seu máximo de 24 h dentro do setor e quantos tiveram também seu máximo geral. Estão incluídas as datas que responderam pelo máximo setorial em pelo menos um ponto. Os dias sem persistência ficam fora desta tabela.
* **Comparacao_seminarios_zonas.csv** permite conferir o cruzamento entre a seleção histórica de zonas e a proporção de área com prioridade receptora anual. Zonas sem suporte territorial têm percentual ausente.

A interpretação dos indicadores e dos limites de comparação consta dos capítulos 4 e 5 e dos apêndices A a C. Os programas correspondentes são diagnostico_direcoes_dissertacao.py, datas_maximos_por_vento.py, figura_frequencia_vento.py e comparar_zoneamento_seminarios.py na pasta codigo. A reprodução dos campos horários depende dos arquivos originais da modelagem, mantidos fora do repositório.
