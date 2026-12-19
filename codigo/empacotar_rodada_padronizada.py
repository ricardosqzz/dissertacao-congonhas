"""Conferência das entradas e geração do pacote portátil para o AERMOD."""
# --raiz contém output/16_revisao_pos_banca/nova_modelagem e temp/revisao_grade/verificacao.
# Requer as seis pastas, Auditoria.json, saídas da verificação e taxas horárias por elemento.
# Gera os arquivos de execução, Conferencia_das_entradas.csv e Entradas_AERMOD_150cm.zip.
from pathlib import Path
from hashlib import file_digest
import shutil,zipfile,json,re,os
import pandas as pd
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--raiz',type=Path,required=True)
p=parser.parse_args().raiz
o=p/'output/16_revisao_pos_banca'
t=p/'temp/revisao_grade'
d=o/'nova_modelagem'
doc='CONGONHAS | AERMOD 26135\nRodada de 01/01/2021 a 31/12/2023\n\nO grupo AEX agrega as mesmas 252 fontes de HOUREMIS nas duas frações. O cadastro anterior de MP10 somava 243 nesse grupo, sem SCOF01 a SCOF05 e WG05 a WG08. A correção afeta apenas o diagnóstico de AEX. Não some AEX aos grupos das empresas nem a ALL. O arquivo EMI permanece igual. As 169 séries nulas decorrem de limiares de erosão não atingidos no vento de referência. Avalie essa hipótese antes da rodada definitiva.\n\nO QUE RODAR\n\n1. Rode A0_PM10 e A0_PM25. Ambos formam a referência comparável.\n2. Rode A1_PM10 e A1_PM25. Compare cada um com o A0 da mesma fração.\n3. A05_PM10 e A05_PM25 são opcionais. Usam metade da variação de A1 em relação ao fator 1. Servem para verificar o efeito da amplitude dos perfis.\n\nCada pasta corresponde a uma única execução trienal. Não execute uma segunda vez a cópia .ADI. A direção do vento é selecionada na análise dos POST, sem rodar os oito setores separadamente.\n\nCOMO EXECUTAR\n\nExtraia o ZIP inteiro ou copie a pasta da execução para um disco com espaço livre. Use pastas separadas para os cenários. Não misture arquivos de uma fração com a outra. Use um caminho curto e mantenha a pasta de saída PM10.AD ou PM25.AD.\n\nA pasta contém AERMOD.INP, uma cópia idêntica em .ADI para uso por lote, receptores.rou, original.sfc, original.pfl e original.emi. O arquivo .ADO é uma saída a ser gerada. As tabelas CSV são para conferência. O modelo não as lê.\n\nNa instalação local do Lakes, executar EXECUTAR.cmd dentro da pasta inicia o AERMOD 26135 convencional com AERMOD.INP. Em outro computador, ajuste a variável MODELO no início do arquivo ou execute o AERMOD 26135 com a pasta escolhida como diretório de trabalho. O comando não usa MPI. No Batcher, selecione o .ADI da mesma pasta e preserve o diretório de trabalho e os arquivos auxiliares. A checagem de entrada usou o executável convencional. Reexportar a partir de um projeto antigo do AERMOD View pode restabelecer as taxas e alturas anteriores.\n\nARMAZENAMENTO\n\nA0 e A1 vêm com a saída completa. Cada execução grava 87 POST, com 29 grupos para 1 h, 24 h e anual. Estime cerca de 130 GB por execução a partir dos arquivos históricos. Reserve ao menos 150 GB livres por pasta completa. Se usar um mesmo disco, transfira e confira os resultados antes de iniciar a próxima. As quatro completas requerem aproximadamente 520 GB só para os POST. Um disco externo deve aceitar arquivos maiores que 4 GB.\n\nA05 vem com saída compacta. Cada execução grava 31 POST, com todos os grupos anuais e ALL em 1 h e 24 h. Estime cerca de 4,5 GB de POST. Reserve pelo menos 10 GB livres por pasta compacta. As duas opções gravam os mesmos 87 PLOT. A opção compacta atende à comparação diurna e noturna de ALL e à contribuição anual. Não permite recuperar todos os grupos na hora de um pico de ALL.\n\nSe necessário, troque a configuração antes de começar. Numa cópia da pasta, execute PREPARAR_ALTERNATIVA.cmd. Ele cria uma pasta irmã independente com a outra opção de saída. Entre nessa nova pasta e use EXECUTAR.cmd. Nunca rode as duas opções na mesma pasta. As concentrações calculadas usam as mesmas entradas físicas. Somente os arquivos solicitados mudam.\n\nCOMO CONFERIR\n\nVerifique a mensagem AERMOD Finishes Successfully, a contagem de erros fatais, o número de receptores e as horas realmente processadas. O intervalo solicitado tem 26.280 horas, 1.095 dias e três anos. O dia adicional de 2024 está nos arquivos auxiliares para compatibilidade e foi excluído por STARTEND. Preserve AERMOD.INP, aermod.out ou .ADO, .err, .sum e a subpasta .AD inteira de cada execução. Para análise, entregue uma pasta por cenário com o nome original. Uma cópia do relatório de execução ajuda a identificar a versão do modelo e eventuais avisos.\n\nO teste prévio em RUNORNOT NOT verificou a leitura dos comandos sem produzir resultados de dispersão. Foram constatados 254 avisos W320 em QS por entrada. São 252 taxas nominais nulas substituídas pelo arquivo de emissões horárias e duas fontes de volume, BRI05VMF e PEN01VMF, com valor zero também na planilha de referência. Não foram adicionadas emissões artificiais para suprimir avisos. A leitura integral do período e os avisos meteorológicos precisam ser conferidos depois de rodar.\n\nDIFERENÇAS ENTRE AS ENTRADAS\n\nA altura de avaliação é de 1,50 m acima do terreno nos 1.497 receptores. Foi adotada a altura já usada para MP2,5. Foram preservados X, Y, elevação, altura de morro, fontes, parâmetros de chaminés, BPIP e grupos. A geometria corresponde aos valores registrados nos POST originais. Não confunda altura de avaliação e cota topográfica.\n\nEm MP2,5 foram atualizados 226 parâmetros de emissão de 18 fontes de origem com os valores conciliados. Dessas, 16 ultrapassavam a tolerância de 0,1%. As outras duas tiveram a precisão alinhada ao memorial. A planilha de referência e os dois arquivos EMI completos de 252 fontes foram mantidos. Não use os EMI de 243 fontes. As referências dos canais POST e PLOT foram deslocadas em 1.000 e validadas como únicas. Nenhuma taxa é multiplicada por 1.000.\n\nAs tabelas Taxas_horarias.csv e Fatores_grupos.csv descrevem os elementos elegíveis para os perfis. h00 corresponde a 00–01 h, primeira posição de HROFDY. A0 não acrescenta EMISFACT. A1 usa 11 grupos de MP10 e oito de MP2,5. A05 aplica 1 + 0,5 × (fator de A1 − 1). A soma diária dos 24 fatores foi conferida para cada elemento. As 252 fontes de HOUREMIS não recebem fatores adicionais. Taxas de volume estão em g/s e de área em g/(s m²). Não some diretamente as colunas de unidades distintas.\n\nCompare A1 e A05 com A0 usando as mesmas horas nas estações, separando 06–22 h e 22–06 h do relógio do modelo, além das médias diárias e do campo anual. A comparação da antiga execução com A0 muda a altura para MP10 e as taxas para MP2,5. O resultado de A1 em relação ao cenário antigo reúne efeitos diferentes. A escolha dos fatores usou informações da rede, portanto uma comparação nos mesmos locais e datas é diagnóstico interno. Para estimar capacidade preditiva, reservar dados independentes.\n\nDocumentos de controle\nCorrecao_MP25.csv contém taxa anterior e nova, unidade e correspondência dos elementos.\nBalanco_1228_fontes.csv confronta o cadastro e os elementos da entrada por poluente.\nAuditoria.json apresenta os arquivos, hashes, contagens de saída e avisos do teste de leitura.\n\nNa conferência das taxas horárias por elemento, o maior desvio relativo da média de 24 h em relação à taxa basal foi inferior a 0,00000034%, decorrente do arredondamento dos fatores.\n'
(d/'LEIA_PRIMEIRO.txt').write_text(doc,encoding='utf-8-sig')
audit=json.loads((d/'Auditoria.json').read_text(encoding='utf8'))
def dig(x):
    with x.open('rb') as h:return file_digest(h,'sha256').hexdigest()
def writecmd(f,code):
    f.write_bytes(code.replace('\n','\r\n').encode('ascii'))
if any(x.suffix.lower() in {'.out','.ado','.err','.pos','.plt','.sum','.log'} for x in d.rglob('*') if x.is_file()):
    raise FileExistsError('A pasta contém resultados. Separe as saídas antes de empacotar.')
rows=[]
assert len(audit['simulacoes'])==6
for name,a in audit['simulacoes'].items():
    q=d/name
    c,pol=name.split('_')
    other='COMPLETO' if c=='A05' else 'COMPACTO'
    default_size=10 if c=='A05' else 150
    assert dig(q/'AERMOD.INP')==dig(q/f'{name}.ADI')
    tsv=pd.read_csv(q/'Taxas_horarias.csv',sep=';')
    assert ((tsv.iloc[:,6:].mean(axis=1)-tsv.taxa_basal).abs()<1e-16+tsv.taxa_basal.abs()*4e-9).all()
    for k,entry in a['entradas'].items():
        assert dig(q/k)==entry['sha256']
        ini=(q/k).read_text('latin1').splitlines()
        grupos=Counter(y for x in ini if x.split()[:2]==['SRCGROUP','AEX'] for y in x.split()[2:])
        horas=Counter(y for x in ini if x.split()[:1]==['HOUREMIS'] for y in x.split()[2:])
        assert grupos==horas and len(horas)==252 and sum(horas.values())==252
        run=q/k
        data=run.read_text(encoding='latin1')
        folder=t/'verificacao'/name/Path(k).stem
        assert (folder/'AERMOD.INP').read_text('latin1')==data.replace('RUNORNOT RUN','RUNORNOT NOT')
        assert len((q/'receptores.rou').read_text().splitlines())==1497
        assert all(l.split()[-1]=='1.50' for l in (q/'receptores.rou').read_text().splitlines())
        post=[line.split() for line in data.splitlines() if line.strip().startswith('POSTFILE')]
        assert len(post)==entry['post']
        for period in ['1','24','ANNUAL']:
            assert sum(r[1]==period for r in post)==(29 if period=='ANNUAL' or len(post)==87 else 1)
        rates=data.splitlines()
        errors=(folder/f'{pol}.err').read_text('latin1')
        flags=[rates[int(r)-1].split() for r in re.findall(r'(?m)^\s*SO W320\s+(\d+)',errors)]
        assert len(flags)==254 and all(x[0]=='SRCPARAM' and float(x[2])==0 for x in flags)
        emi={tok for ln in rates if ln.strip().startswith('HOUREMIS ') for tok in ln.split()[2:]}
        assert set(v[1] for v in flags)==emi|{'BRI05VMF','PEN01VMF'}
        rows.append([name,k,'completa'if len(post)==87 else 'compacta',len(post),87,1497,1.50,len(emi),a['HROFDY'],len(flags),0,entry['sha256']])
    run=r'''@echo off
setlocal
set "MODELO=C:\Program Files (x86)\Lakes\AERMOD View\Models\AERMOD_26135.exe"
cd /d "%~dp0" || exit /b 1
if not exist "%MODELO%" goto missing
for %%f in (AERMOD.INP original.emi original.sfc original.pfl receptores.rou) do if not exist "%%f" goto missing
if not exist "__POL__.AD" mkdir "__POL__.AD"
if exist "aermod.out" goto running
if exist "__POL__.AD\*.POS" goto running
if exist "__POL__.AD\*.PLT" goto running
if exist "__POL__.sum" goto running
if exist "__POL__.err" goto running
if exist "execucao.log" goto running
echo Pasta atual: "%CD%"
echo Confira pelo menos __SIZE__ GB livres antes de prosseguir.
choice /C SN /M "Executar agora"
if errorlevel 2 exit /b 0
"%MODELO%" > execucao.log 2>&1
if errorlevel 1 goto failed
findstr /C:"AERMOD Finishes Successfully" aermod.out >nul
if errorlevel 1 goto failed
echo AERMOD concluido. Confira avisos, horas e arquivos em __POL__.AD.
pause
exit /b 0
:running
echo Ja existem resultados ou uma execucao nesta pasta. Use uma pasta nova.
pause
exit /b 2
:missing
echo Verifique o caminho de MODELO e os arquivos de entrada.
pause
exit /b 3
:failed
echo Examine execucao.log, aermod.out e __POL__.err.
pause
exit /b 4
'''.replace('__POL__',pol)
    writecmd(q/'EXECUTAR.cmd',run.replace('__SIZE__',str(default_size)))
    writecmd(q/'INICIAR_ALTERNATIVA.txt',run.replace('__SIZE__',str(160-default_size)))
    alt=r'''@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "NOVA=..\__NAME_____ALT__"
if exist "%NOVA%" goto stop
mkdir "%NOVA%\__POL__.AD" || goto stop
for %%i in (original.emi original.sfc original.pfl receptores.rou Fatores_grupos.csv Taxas_horarias.csv) do copy /b "%%i" "%NOVA%\%%i" >nul || goto stop
copy /b "__ALT__.INP" "%NOVA%\AERMOD.INP" >nul || goto stop
copy /b "__ALT__.INP" "%NOVA%\__NAME_____ALT__.ADI" >nul || goto stop
copy /b "INICIAR_ALTERNATIVA.txt" "%NOVA%\EXECUTAR.cmd" >nul || goto stop
echo Alternativa pronta em "%NOVA%". Entre nessa pasta para executar.
pause
exit /b 0
:stop
echo Verifique se o destino ja existe, o pacote esta completo e ha espaco em disco.
pause
exit /b 1
'''.replace('__NAME__',name).replace('__ALT__',other).replace('__POL__',pol)
    assert '__' not in alt,(name,alt)
    writecmd(q/'PREPARAR_ALTERNATIVA.cmd',alt)
pd.DataFrame(rows,columns=['pasta','entrada','saida','POST','PLOT','receptores','altura_m','HOUREMIS','HROFDY','W320_QS','fatais_leitura','sha256']).to_csv(d/'Conferencia_das_entradas.csv',sep=';',encoding='utf-8-sig',index=False)
for pol in ['PM10','PM25']:
    f=d/f'A0_{pol}'/'AERMOD.INP'
    def clean(tx):return [x.split()for x in tx.read_text('latin1').splitlines() if x.strip() and x.split()[0]not in ['EMISFACT','TITLEONE','POSTFILE']]
    for c in ['A1','A05']:assert clean(f)==clean(d/(c+'_'+pol)/'AERMOD.INP')
print('OK validações finais',len(rows),flush=True)
z=o/'Entradas_AERMOD_150cm.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=4)as bundle:
    for x in sorted(d.rglob('*')):
        if x.is_file():
            assert x.suffix.lower()not in ['.out','.ado','.err','.pos','.plt']
            bundle.write(x,x.relative_to(d))
        elif x.suffix.lower()=='.ad':bundle.mkdir(str(x.relative_to(d)).replace('\\','/')+'/')
with zipfile.ZipFile(z)as bundle:assert bundle.testzip() is None
print(z,z.stat().st_size,flush=True)
