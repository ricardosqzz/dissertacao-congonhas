"""Sensibilidade do acionamento à origem do vento. Não produz arquivo de emissão."""
# --raiz contém output/16_revisao_pos_banca/auditoria_emissoes_e_referencias e os arquivos anuais de Ouro Branco em dados_INMET.
# INMET A513 com hora UTC, rajada máxima e velocidade horária. WRF_SAM.xlsx com WindGst em m/s.
# Saídas anuais e diárias em UTC−3. Os limites são os da parametrização do projeto.
from pathlib import Path
import pandas as pd
import numpy as np
from openpyxl import load_workbook
import argparse
q=argparse.ArgumentParser()
q.add_argument('--raiz',type=Path,required=True)
p=q.parse_args().raiz
d=p/'output/16_revisao_pos_banca/auditoria_emissoes_e_referencias'
df=pd.read_csv(d/'Diagnostico_252.csv',sep=';')
v=[]
for f in sorted((d/'dados_INMET').glob('*A513*CSV')):
    x=pd.read_csv(f,skiprows=8,encoding='latin1',sep=';',decimal=',')
    assert 'RAJADA' in x.columns[17]
    ts=pd.to_datetime(x.iloc[:,0]+' '+x.iloc[:,1].str[:4],format='%Y/%m/%d %H%M')
    v.append(pd.DataFrame({'fim_UTC':ts,'rajada':x.iloc[:,17],'vento':x.iloc[:,18]}))
y=pd.concat(v).set_index('fim_UTC').sort_index()
assert y.index.is_unique and len(y)==26280
print('rajadas',y.groupby(y.index.year).rajada.agg(['count','min','max']))
y=y.where(y>=0)
w=load_workbook(p/'houremiss/WRF_SAM.xlsx',data_only=True,read_only=True)
wrf=np.array([r[14]for r in w.active.iter_rows(min_row=2,values_only=True)])
w.close()
sumario=[]
cont=[]
for offset in [4,3]:
    j=y.copy()
    j.index-=pd.Timedelta(hours=offset)
    j=j.reindex(pd.date_range('2021-01-01',periods=26280,freq='h'))
    j['WRF']=wrf
    if offset==4:print('inversões',(j.rajada<j.vento).sum(),j.rajada.max(),j.rajada.idxmax())
    j.loc[j.rajada<j.vento,'rajada']=np.nan
    a=j.groupby(j.index.date).agg({'rajada':['count','max'],'WRF':'max'})
    a.columns=['n','max_INMET','max_WRF']
    a.index=pd.to_datetime(a.index)
    a=a[a.n==24]
    if offset==4:a.to_csv(d/'Dias_pareados_A513.csv',sep=';',encoding='utf-8-sig',index_label='data')
    for ano in [2021,2022,2023,0]:
        z=a.loc[a.index.year==ano] if ano else a
        sumario.append(['Término' if offset==4 else 'Hora rotulada',str(ano or 'Triênio'),len(z),z.max_INMET.max(),z.max_WRF.max(),z.max_INMET.quantile(.95),z.max_WRF.quantile(.95),z.max_INMET.corr(z.max_WRF,method='pearson')])
        for lim,grupo in df[df.horas_positivas==0].groupby('limiar_atrito'):
            cut=grupo.vento_critico.mean()
            assert np.allclose(grupo.vento_critico,cut)
            cont.append(['Término' if offset==4 else 'Hora rotulada',str(ano or 'Triênio'),lim,cut,len(grupo),(z.max_INMET>cut).sum(),(z.max_WRF>cut).sum()])
for name,tab in [('Comparativo_A513',pd.DataFrame(sumario,columns=['relogio','ano','dias','max_INMET','max_WRF','p95_INMET','p95_WRF','r'])),('Gatilho_A513',pd.DataFrame(cont,columns=['relogio','ano','limiar','vento','ids','dias_INMET','dias_WRF']))]:
    tab.to_csv(d/(name+'.csv'),sep=';',index=False,encoding='utf-8-sig')
    print(tab.loc[tab.ano=='Triênio'].round(3).to_string(index=False))
