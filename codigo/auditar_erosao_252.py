"""Auditoria independente das séries de erosão da grade trienal."""
# --raiz contém houremiss (WRF_SAM.xlsx, áreas) e qar_met (VV da estação).
# Parâmetros por aba de fonte, mapeamento e áreas em output/12_houremiss. Taxas SO HOUREMIS em nova_modelagem.
# Saídas em output/16_revisao_pos_banca/auditoria_emissoes_e_referencias. Testes de limiar não substituem o EMI.
from pathlib import Path
from openpyxl import load_workbook
import numpy as np
import pandas as pd
import datetime as dt
import argparse, json, hashlib, re

ap=argparse.ArgumentParser()
ap.add_argument('--raiz',type=Path,required=True)
p=ap.parse_args().raiz
d=p/'output/12_houremiss'
o=p/'output/16_revisao_pos_banca'
out=o/'auditoria_emissoes_e_referencias'
out.mkdir(exist_ok=True)
def load(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def save(x,fn):x.to_csv(out/(fn+'.csv'),index=False,encoding='utf-8-sig',sep=';',float_format='%.12g')
def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
meta=load(d/'memoria_calculo.json')
areas=load(d/'fatores_area_houremiss.json')
extra=load(d/'sensibilidade_WG_SCOF_1h/manifesto.json')
# Datas e rajadas
def sheet(path):
    w=load_workbook(path,read_only=True,data_only=True)
    data=list(w.active.values)
    w.close()
    return data
tab=sheet(p/'houremiss/WRF_SAM.xlsx')
assert 'WindGst (m/s)' in tab[0][14] and 'Prec (mm)' in tab[0][11]
x=pd.DataFrame(tab[1:]).iloc[:,:15].to_numpy(dtype=float)
calendar=pd.date_range('2021-01-01',periods=26280,freq='h')
assert np.array_equal(x[:,:4],np.c_[calendar.year%100,calendar.month,calendar.day,calendar.hour+1])
gust=x[:,14]
assert np.isfinite(x[:,[9,11,14]]).all() and x[:,[9,11,14]].min()>=0
daily=gust.reshape(-1,24)
peak=np.argmax(daily,axis=1)+np.arange(1095)*24
rain=x[:,11].reshape(-1,24).sum(1)
months=calendar[::24].to_period('M')
mit=1-pd.Series(rain>.254,index=months).groupby(level=0).transform('mean').to_numpy()
assert mit.min()>0 and np.allclose(mit,[a[-1] for a in meta['daily']])
assert np.allclose(gust[peak],[a[4]for a in meta['daily']])
print('WRF',calendar[np.argmax(gust)],gust.max(),mit.min(),(gust<x[:,9]).sum(),flush=True)
met=pd.DataFrame(dict(data=calendar[::24].date,hora_final=calendar[peak].hour+1,rajada=gust[peak],chuva_mm=rain,fator_mes=mit))
save(met,'Diario_WRF')
# Contraste da série de referência com a velocidade de vento de Casa de Pedra
obs=sheet(next((p/'qar_met/congonhas').glob('*Casa de Pedra*2023*xlsx')))
j=next(r.index('VV')for r in obs if 'VV' in r)
vv=pd.DataFrame([(r[0],r[j])for r in obs if isinstance(r[0],dt.datetime) and isinstance(r[j],(int,float)) and 0<=r[j]<100],columns=['instante','VV'])
vv=vv.groupby(vv.instante.dt.date).VV.max()
par={}
hist=[]
for name in sorted(set(z['workbook']for z in meta['parameters'])):
    wb=load_workbook(p/'houremiss'/name,read_only=True,data_only=True)
    a=list(wb['VELOCIDADE DO VENTO'].iter_rows(max_col=2,values_only=True))
    label=a[2][1]
    if a[0][0]=='Fator de rajada':
        label='CSN Pires • calculada'
        a=list(wb['VELOCIDADE DO VENTO'].iter_rows(min_col=12,max_col=13,max_row=370,values_only=True))
    wind=pd.DataFrame([(k.date(),float(v)) for k,v in a if isinstance(k,dt.datetime) and k.year==2023 and isinstance(v,(float,int)) and 0<=v<100],columns=['data','vento']).groupby('data').vento.max()
    joined=pd.concat([vv,wind],axis=1).dropna().query('VV>0 and vento>0')
    ratio=joined.vento/joined.VV
    if 'BVC' in name:cdn=wind.copy()
    else:
        if label=='CSN Pires • calculada':print('PIRES',wind.max(),len(wind),len(wind[wind>0]),flush=True)
    hist.append([name,label,len(wind),wind.min(),wind.max(),len(ratio),ratio.median(),int(np.isclose(ratio,ratio.median(),rtol=1e-6).sum())])
    if 'BVC' in name:save(joined.reset_index().assign(razao=ratio.values),'Contraste_Casa_de_Pedra')
    for a0 in [f for f in meta['parameters'] if f['workbook']==name]:
        src=a0['source']
        vals=next(wb[src].iter_rows(min_row=4,max_row=4,values_only=True))
        pile=a0['pile']
        th,n,ar,ctl=vals[0],vals[1],vals[15 if pile else 3],vals[38 if pile else 10]
        assert np.allclose([th,n,ar,ctl],[a0[k] for k in ['threshold','disturbances','area_m2','control']]),src
        coeff=np.array(vals[2:6],float)*.1 if pile else np.array([.053])
        weights=np.array(vals[16:20])/ar if pile else np.array([1.])
        assert np.allclose(weights,a0['weights']) and abs(sum(weights)-1)<1e-6 and n==1 and ctl<1 and min(weights)>=0
        par[src]=(name,label,wind,th,ar,ctl,coeff,weights)
    wb.close()
save(pd.DataFrame(hist,columns=['arquivo','rotulo','dias_com_valor','min','max','dias_com_VV','razao_mediana','dias_razao_mediana']),'Memoriais')
print('memoriais',hist[:2],len(par),flush=True)
# Reconstrução de cada fonte
ids=[a for a,b in meta['mapping']]+extra['ids']
assert len(set(ids))==252
ex={(e['poluente'],e['id']):e for e in extra['parametros']}
outcomes=[]
mass=[]
for pol,k in [('PM25',.075),('PM10',.5)]:
    fn='A0_'+pol
    f=o/'nova_modelagem'/fn/'original.emi'
    assert all(sha(f)==sha(o/'nova_modelagem'/(s+'_'+pol)/'original.emi') for s in ['A1','A05'])
    with f.open('rb')as stream:
        arr=np.zeros((26304,252))
        for i,ts in enumerate(pd.date_range('2021-01-01',periods=26304,freq='h')):
            head=f'SO HOUREMIS {ts.year} {ts.month:2d} {ts.day:2d} {ts.hour+1:2d} '.encode()
            lines=[stream.readline() for _ in range(252)]
            assert all(l.startswith(head)for l in lines),i
            names,values=zip(*(r[len(head):].split()for r in lines))
            if i==0:expected=tuple(v.encode() for v in ids)
            assert names==expected
            arr[i]=values
        assert not stream.read().strip() and not arr[-24:].any()
    arr=arr[:26280]
    assert np.isfinite(arr).all() and arr.min()>=0
    if pol=='PM25':fine=arr.copy()
    else: assert (fine<=arr+1e-13).all()
    for j,sid in enumerate(ids):
        actual=arr[:,j]
        calc=np.zeros(26280)
        if sid in areas:
            a=areas[sid]
            src=a['id_original']
            name,label,wind,th,ar,ctl,cf,wt=par[src]
            area=a['area_entrada']
            frac=a['area_inventario_fracao']
            assert abs(frac/area-a['fator_taxa'])<1e-8
            diff=(gust[peak,None]*cf-th).clip(min=0)
            calc[peak]=((58*diff**2+25*diff)@wt)*k*(1-ctl)*mit*frac/area/3600
            typ='Pilha' if len(cf)>1 else 'Plana'
            mov=0
        else:
            a=ex[(pol,sid)]
            name='Complemento WG e SCOF'
            src=sid
            th=a['limiar_m_s']
            area=a['area_modelo_m2']
            frac=a['area_emissora_m2']
            cf=np.array([.053])
            wt=np.array([1.])
            mov=a['movimentacao_g_s']
            assert np.max(gust)*cf[0]<th
            calc[:]=mov/area
            typ='Plana e movimentação' if mov>0 else 'Plana complementar'
            wind=pd.Series(dtype=float)
            ctl=np.nan
            label='Sem série própria na memória complementar'
        mx=cf[wt>0].max()
        vel=th/mx
        delta=abs(calc-actual).max()
        assert np.allclose(calc,actual,rtol=1e-8,atol=1e-18),(sid,delta,calc.max(),actual.max())
        for y in range(3):
            sel=slice(8760*y,8760*(y+1))
            mass.append([sid,pol,2021+y,int((actual[sel]>0).sum()),float(actual[sel].sum()*area*.0036),float(calc[sel].sum()*area*.0036),delta])
        if pol=='PM10':
            n=int((actual>0).sum())
            reason='Movimentação contínua' if mov else 'Erosão calculada' if n else 'Vento abaixo do limiar'
            outcomes.append([sid,src,typ,reason,n,th,mx,vel,gust.max()*mx,ctl,frac,area,round(float(actual.sum()*area*.0036),11),name,label,len(wind),wind.max(),(int((wind>vel).sum()) if len(wind) else None),int((gust[peak]>vel).sum()),int((gust[peak][730:]>vel).sum()),int((gust[peak]*1.05>vel).sum()),int((gust[peak]*1.10>vel).sum()),int((gust[peak]*1.25>vel).sum())])
    print(pol,'conferido',flush=True)
df=pd.DataFrame(outcomes,columns=['id','origem','geometria','motivo','horas_positivas','limiar_atrito','coef_max','vento_critico','atrito_max','controle','area_referencia','area_modelo','MP10_t_trienio','arquivo','vento_memorial','dias_memorial','max_memorial','dias_acima_memorial','dias_acima_WRF','dias_acima_WRF23','mais_5','mais_10','mais_25'])
df['pares_2023']=0
df['pares_acima_memorial']=0
df['pares_acima_WRF']=0
for j,sid in enumerate(ids[:243]):
    series=par[areas[sid]['id_original']][2]
    joint=pd.concat([series.rename('mem'),met.set_index('data').rajada],axis=1).dropna().query('mem>0')
    df.loc[j,['pares_2023','pares_acima_memorial','pares_acima_WRF']]=[len(joint),int((joint.mem>df.vento_critico[j]).sum()),int((joint.rajada>df.vento_critico[j]).sum())]
df.loc[243:,['pares_2023','pares_acima_memorial','pares_acima_WRF']]=np.nan
save(df,'Diagnostico_252')
save(pd.DataFrame(mass,columns=['id','poluente','ano','n_positivos','t_arquivo','t_recalculada','max_dif_taxa_trienio']),'Balanco_horario')
print(df.groupby(['geometria','motivo']).size())
print(df.query("horas_positivas==0").groupby('limiar_atrito').size())
print(df.query("horas_positivas==0")[['dias_acima_memorial','mais_5','mais_10','mais_25']].gt(0).sum())
