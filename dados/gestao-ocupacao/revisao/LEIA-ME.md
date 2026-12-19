# Revisão da literatura de Congonhas

O protocolo inicial e as buscas foram registrados localmente em 19 de dezembro de 2026. A extensão B08-B09 foi elaborada depois da coleta B01-B07. Os dois registros preservam os critérios de seleção. As consultas adotam a data de publicação disponível em cada base. O ano mostrado nas citações corresponde ao volume editorial quando identificado.

## Leitura

Abra o arquivo index.html em um navegador ou a versão em PDF. Os CSV usam UTF-8 com BOM e ponto e vírgula como separador. Se o Excel alterar automaticamente os identificadores, importe as colunas de DOI, código e ano como texto.

- Buscas.csv registra todas as consultas de identificação, incluindo a resposta sem registros, campos, expressões, horários, endereço e hash SHA-256 da página original.
- Ocorrencias.csv vincula cada posição no retorno ao registro e à obra após a conferência das versões.
- Triagem.csv registra uma decisão por ficha da atualização. S46 e S47 são versões de S40 e S44. A avaliação de elegibilidade começa com 55 trabalhos. Há 34 exclusões iniciais, 4 textos não recuperados, uma exclusão integral e 16 inclusões.
- Matriz.csv contém os 16 artigos selecionados e um artigo adicional do acervo, R16. As funções indicadas por objetivo são interpretativas e podem se sobrepor. O campo fundamento descreve o princípio mobilizado, sem atribuir uma teoria formal ao autor.
- Acervo.csv registra as citações da dissertação e as obras mantidas em reserva. Os números C01-C80 preservam a tabela anterior. C81-C89 são artigos incorporados e C90-C91 são diretrizes de relato. Os identificadores designam registros, independentemente da ordem alfabética das referências impressas.
- Conferencia.csv reúne consultas complementares de acesso, metadados e verificações manuais documentadas. Uma resposta HTTP bem-sucedida pode ser apenas a página do editor. O estado da leitura está na tabela de triagem.
- Estrategias_futuras.csv contém propostas para Scopus e Web of Science, sem resultados atribuídos. O campo combinado pode operar de forma diferente em cada plataforma.
- As fontes anteriores são a bibliografia da versão 35b1b45, a planilha Referencias_e_temas.xlsx e o catálogo pós-banca. Para as referências herdadas, o registro demonstra a proveniência disponível e a finalidade. A busca histórica não documentada permanece desconhecida.

## Repetir a recuperação

Use Python 3.10 ou mais recente, com acesso à internet. Extraia o pacote e abra um terminal na mesma pasta dos dois arquivos JSON. Execute cada comando com uma pasta de saída nova.

```
python buscar.py --destino coleta
python buscar.py --destino adicional --extensao
```

Cada busca salva as respostas e um diario.jsonl. Confira os retornos de cada ID e os status antes da triagem. Os índices recebem trabalhos e correções retrospectivas. Compare os DOI e os IDs das bases com Ocorrencias.csv, pois a ordem da resposta pode variar. Recursos e políticas de acesso das plataformas também podem mudar.

Normalize DOI para minúsculas, retire o prefixo do resolvedor e compare identificadores, títulos, anos e autores. Confira manualmente as versões. Para novos trabalhos, registre o tipo de documento e aplique os critérios antes de extrair os resultados. A execução automatiza a consulta. A seleção e a avaliação crítica exigem leitura. Mantenha decisões discordantes registradas para conferência independente.

## Escopo e limitações

Os objetivos 1 a 4 correspondem a regionalização, relação entre emissão e concentração, contribuições e controle, e exposição e saúde. As etapas foram organizadas como revisão temática estruturada. Não houve registro externo prévio nem duplicação independente da triagem. A presença em uma base não comprova revisão por pares. A ausência de acesso não indica baixa qualidade.

O pacote não distribui cópias integrais de artigos de terceiros. Acesse os textos pelos endereços das fichas. Consulte a [versão online](https://ricardosqzz.github.io/dissertacao-congonhas/gestao-ocupacao/revisao/) para navegar até o texto e a tabela bibliográfica.


## Consulta pela instituição

Abra [o guia de buscas](buscas.html) para copiar as expressões. Registre cada consulta em Diario_buscas.csv. A proposta atual usa TITLE e ABS na Scopus e TI, AB e DOP na Web of Science Core Collection. B08 aceita distribuição dos termos entre título e resumo. A alteração afeta somente as estratégias pendentes. O histórico de OpenAlex e Europe PMC e as 17 fichas permanecem inalterados.
