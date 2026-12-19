"""Frequências de concentrações elevadas e participação de cada setor no envelope geral."""
# --raiz aponta para out-aermod, output/16_revisao_pos_banca e calendário meteorológico.
# ALL de 1 h (X, Y, C, DATE), calendário (CODE, valid, direction), máximos, receptor_id e população.
# Saídas em vento/sintese_dissertacao. CSV por direção e mapas tabulares por receptor, sem dados individuais.
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

DIR=['N','NE','L','SE','S','SO','O','NO']

# Leitura do POST de largura fixa e conferência das horas
def hourly(f,cal,rec):
    with f.open('rb') as h:
        while (l:=h.readline()).startswith(b'*'):pass
        start=h.tell()-len(l)
    form=np.dtype({'names':['x','y','val','code'],'formats':['S14','S14','S14','S8'],'offsets':[0,14,28,89],'itemsize':109})
    assert len(l)==109 and f.stat().st_size-start==26304*1497*109
    mm=np.memmap(f,mode='r',offset=start,dtype=form,shape=(26304,1497))
    xy=pd.DataFrame({'X':mm['x'][0].astype(float),'Y':mm['y'][0].astype(float),'pos':np.arange(1497)})
    ids=rec.reset_index().merge(xy,on=['X','Y'],how='left',validate='one_to_one')
    idx=ids.pos.astype(int).to_numpy()
    assert list(ids.receptor_id)==list(rec.index)
    assert np.array_equal(mm['code'][:26280,0].astype(int),cal.CODE)
    assert np.array_equal(mm['code'][:26280,-1].astype(int),cal.CODE)
    for i in [0,8760,17520,26279]:
        assert np.array_equal(mm['x'][i],mm['x'][0]) and np.array_equal(mm['y'][i],mm['y'][0])
    return mm['val'][:26280][cal.valid.to_numpy()][:,idx].astype(float)

def calc(root):
    o=root/'output/16_revisao_pos_banca'
    w=o/'vento'
    d=w/'sintese_dissertacao'
    d.mkdir(exist_ok=True)
    cal=pd.read_csv(w/'calendario_vento_horario.csv')
    ok=cal[cal.valid].reset_index(drop=True)
    assert len(ok)==24892 and set(ok.direction)==set(DIR)
    strata=2*((ok.CODE//10000%100-1)//3)+((ok.CODE%100).between(7,22)).astype(int)
    weights=strata.value_counts(normalize=True).sort_index()
    assert len(weights)==8
    cells=pd.read_csv(o/'gestao_voronoi/classificacao_celulas.csv')
    days=pd.read_csv(w/'dias_direcao_persistente.csv')
    hours=pd.read_csv(w/'horas_por_direcao.csv').set_index('direction')
    summary=[];overall=[];units=[];parts=[]
    for pol,folder in [('PM25','PM2-5'),('PM10','PM10')]:
        ann=cells[(cells.poluente==pol)&(cells.periodo=='anual')].set_index('receptor_id').sort_index()
        annual=ann.prioridade_receptora.to_numpy()
        for period in ['1h','24h','anual']:
            ref=pd.read_csv(o/'cenario_geral'/f'{pol}_{period}_receptores.csv').set_index('receptor_id').sort_index()
            assert len(ref)==1008 and ref.index.equals(ann.index)
            general=ref.concentration
            overall.append([pol,period,*general.quantile([.05,.5,.95,1]).values,general[annual].median()])
            if period=='anual':continue
            cond=pd.read_csv(w/'analises_espaciais'/f'{pol}_{period}_receptores.csv')
            mx=cond.pivot(index='receptor_id',columns='direction',values='concentration')[DIR]
            assert mx.index.equals(ref.index)
            assert (mx.max(axis=1)<=general+1e-5).all()
            win=cond.pivot(index='receptor_id',columns='direction',values='event_code')[DIR].eq(ref.event_code,axis=0)
            assert win.equals(mx.sub(general,axis=0).abs().le(1e-5))
            assert (win.sum(axis=1)<=1).all()
            print(pol,period,'fora da persistência',int((win.sum(axis=1)==0).sum()),flush=True)
            if period=='1h':
                conc=hourly(root/'out-aermod'/folder/'01_GALL.POS',cal,ref)
                assert np.allclose(conc.max(axis=0),general,atol=1e-6,rtol=0)
                thresholds=np.quantile(conc,.95,axis=0,method='linear')
                exceed=conc>thresholds
            for j,wind in enumerate(DIR):
                group=cond[cond.direction==wind].set_index('receptor_id').sort_index()
                mask=win[wind]
                main=group.loc[mask,'dominant_group'].value_counts()
                n=int(mask.sum())
                count=hours.at[wind,'total_hours' if period=='1h' else 'persistent_days']
                row=[pol,period,wind,int(count),n,int(mask[annual].sum()),group.concentration.median(),int((group.concentration>general.quantile(.8)).sum()),main.index[0] if n else '',int(main.iloc[0]) if n else 0]
                if period=='1h':
                    selected=(ok.direction==wind).to_numpy()
                    assert selected.sum()==count and np.allclose(conc[selected].max(axis=0),mx[wind],rtol=0,atol=1e-6)
                    crude=100*exceed[selected].mean(axis=0)
                    adj=np.zeros(len(ref))
                    for k,weight in weights.items():
                        block=selected & (strata==k).to_numpy()
                        assert block.sum()>0
                        adj+=100*weight*exceed[block].mean(axis=0)
                        parts.append([pol,wind,int(k//2+1),'06-22' if k%2 else '22-06',int(block.sum()),weight])
                    row.extend([crude.mean(),adj.mean(),adj[annual].mean()])
                    units.append(pd.DataFrame({'poluente':pol,'setor':wind,'receptor_id':ref.index,'p95':thresholds,'freq_pct':crude,'freq_pad_pct':adj,'prioridade_anual':annual}))
                else:
                    assert set(group.event_code//100)<=set(days.loc[days.eligible & (days.direction_idx==j),'day'])
                    row.extend([None]*3)
                summary.append(row)
    sc=pd.DataFrame(summary,columns=['poluente','duracao','vento','n','maximos','maximos_prioridade','mediana','acima_p80_geral','grupo_modal','n_grupo','freq','freq_pad','freq_prior'])
    sc.to_csv(d/'Setores.csv',index=False)
    pd.concat(units).to_csv(d/'Frequencias_receptores.csv',index=False)
    pd.DataFrame(parts,columns=['poluente','setor','trimestre','faixa','horas','peso']).to_csv(d/'Estratos.csv',index=False)
    pd.DataFrame(overall,columns=['poluente','duracao','p05','mediana','p95','max','mediana_prioridade_anual']).to_csv(d/'Geral.csv',index=False)
    print(sc.round(2).to_string(index=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raiz',type=Path,required=True)
    calc(parser.parse_args().raiz)
