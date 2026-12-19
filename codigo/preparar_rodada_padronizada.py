"""Entradas trienais independentes para a grade de Congonhas."""
# Raiz do projeto em --raiz. ADI base, ADI revisado e Correcao_ADI_PM25.csv (expanded_id, new_native).
# Receptores nos POST anuais (X, Y, ZELEV, ZHILL), AERMET-3Y.SFC/PFL e EMI de 252 fontes.
# Perfis em Entradas_AERMOD_pre_rodada (EMISFACT HROFDY e id_fonte, grupo). Saída em nova_modelagem.
# --exe recebe o executável AERMOD 26135 para verificar entradas sem simular a dispersão.
from pathlib import Path
from collections import defaultdict,Counter
from decimal import Decimal
from hashlib import file_digest
import argparse, csv, json, shutil, subprocess, re, zipfile
import pandas as pd
import numpy as np

def digest(f):
    with f.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()

def lines(f):
    return f.read_text('latin1').splitlines()

def writing(f,data):
    f.write_bytes(('\r\n'.join(data)+'\r\n').encode('latin1'))

def records(data,key):
    return [x.split() for x in data if x.strip().startswith(key+' ')]


# Grupo diagnóstico das séries horárias
def conciliar_aex(data):
    ids=[sid for x in records(data,'HOUREMIS') for sid in x[2:]]
    aex=[sid for x in records(data,'SRCGROUP') if x[1]=='AEX' for sid in x[2:]]
    assert len(ids)==len(set(ids))==252 and len(set(aex))==len(aex)
    assert set(aex)<=set(ids)
    faltam=[sid for sid in ids if sid not in aex]
    if faltam:
        assert set(faltam)=={'SCOF01','SCOF02','SCOF03','SCOF04','SCOF05','WG05','WG06','WG07','WG08'}
        k=max(j for j,x in enumerate(data) if x.split()[:2]==['SRCGROUP','AEX'])+1
        data=data[:k]+['   SRCGROUP AEX      '+' '.join(faltam[i:i+6]) for i in range(0,len(faltam),6)]+data[k:]
    assert Counter(sid for x in records(data,'SRCGROUP') if x[1]=='AEX' for sid in x[2:])==Counter(ids)
    return data

def params(data):
    return {x[1]:x[2:] for x in records(data,'SRCPARAM')}

def assert_same(a,b):
    assert len(a)==len(b)
    for x,y in zip(a,b):
        if x!=y:
            u,v=x.split(),y.split()
            assert u[:1]==['SRCPARAM'] and u[:2]==v[:2] and u[3:]==v[3:], (x,y)

# Receptores comuns e altura acima do terreno
def receptors(raiz):
    frames=[]
    for d in ('PM10','PM2-5'):
        f=raiz/'out-aermod'/d/'AN_GALL.POS'
        m=pd.read_csv(f,sep=r'\s+',comment='*',header=None,usecols=[0,1,3,4,5])
        assert len(m)==4491 and np.isfinite(m.values).all()
        assert set(m[5])==({0.} if d=='PM10' else {1.50})
        for i in range(3):
            part=m.iloc[i*1497:(i+1)*1497,:4].to_numpy()
            assert len(set(map(tuple,part[:,:2])))==1497
            frames.append(part)
    assert all(np.array_equal(frames[0],z) for z in frames)
    return [f'   DISCCART {x:.5f} {y:.5f} {z:.2f} {hill:.2f} 1.50' for x,y,z,hill in frames[0]]

# Perfis em hora local e conservação de massa
def factors(hist,case,pol):
    source=hist/pol/case/'AERMOD_2021.INP'
    ff=defaultdict(list)
    for x in records(lines(source),'EMISFACT'):
        assert x[2]=='HROFDY'
        ff[x[1]].extend(Decimal(v) for v in x[3:])
    assert all(len(z)==24 and min(z)>0 and abs(sum(z)-24)<Decimal('0.000001') for z in ff.values())
    return ff

def write_factors(f,id_group,typ,base,ff,pol):
    out={}
    with f.open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.writer(stream,delimiter=';')
        hrs=[f'h{j:02d}' for j in range(24)]
        w.writerow(['poluente','grupo','id_fonte','tipo','unidade_aermod','taxa_basal',*hrs])
        for sid,group in id_group.items():
            fac=ff.get(sid,[Decimal(1)]*24)
            rate=Decimal(base[sid][0])
            unit='g/s' if typ[sid]=='VOLUME' else 'g/(s m2)'
            assert typ[sid] in {'AREA','AREAPOLY','VOLUME'}
            assert out.setdefault(group,fac)==fac
            w.writerow([pol,group,sid,typ[sid],unit,rate,*[f'{rate*z:.13g}' for z in fac]])
    with f.with_name('Fatores_grupos.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.writer(stream,delimiter=';')
        w.writerow(['grupo','elementos',*hrs])
        for gid,fac in sorted(out.items()):
            w.writerow([gid,list(id_group.values()).count(gid),*fac])
    return len(out)

# Escrita dos dois níveis de saída
def build(base,pol,case,ff,full):
    raw=[]
    added=False
    for line in base:
        x=line.split()
        if not x or line.lstrip().startswith('**'):
            continue
        k=x[0]
        if k=='TITLEONE':line='   TITLEONE CONGONHAS '+case+' '+pol+' 2021-2023 ZFLAG 1.50 M'
        if k=='FLAGPOLE':continue
        if k=='RUNORNOT':raw.append('   FLAGPOLE 1.50')
        if k=='INCLUDED':line='   INCLUDED receptores.rou'
        if k=='SURFFILE':line='   SURFFILE original.sfc'
        if k=='PROFFILE':line='   PROFFILE original.pfl'
        if k=='HOUREMIS':line='   HOUREMIS original.emi '+' '.join(x[2:])
        if k=='SRCGROUP' and not added:
            for sid,seq in ff.items():
                for h in (0,12):
                    raw.append(f'   EMISFACT {sid} HROFDY '+' '.join(str(z) for z in seq[h:h+12]))
            added=True
        if x==['ME','FINISHED']:raw.append('   STARTEND 2021 01 01 2023 12 31')
        if k in {'POSTFILE','PLOTFILE'}:
            if k=='POSTFILE' and not full and x[2]!='ALL' and x[1]!='ANNUAL':continue
            line='   '+' '.join(x[:-1])+' '+str(1000+int(x[-1]))
        raw.append(line)
    assert added and len(records(raw,'FLAGPOLE'))==1 and len(records(raw,'STARTEND'))==1
    ou=records(raw,'POSTFILE')+records(raw,'PLOTFILE')
    assert len(ou)==len({x[-1] for x in ou})==len({x[-2].upper() for x in ou})==len({tuple(x[:3])for x in ou})
    assert len(records(raw,'POSTFILE'))==(87 if full else 31)
    assert len(records(raw,'PLOTFILE'))==87
    assert max(map(len,raw))<=512
    return raw

def verify(exe,folder,raw):
    folder.mkdir(parents=True,exist_ok=True)
    data=['   RUNORNOT NOT' if l.strip()=='RUNORNOT RUN' else l for l in raw]
    assert records(data,'RUNORNOT')==[['RUNORNOT','NOT']]
    writing(folder/'AERMOD.INP',data)
    with (folder/'check.log').open('wb') as log:
        subprocess.run([str(exe)],cwd=folder,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),check=True,timeout=240)
    out=(folder/'aermod.out').read_text('latin1')
    assert 'AERMOD Finishes Successfully' in out, out[-1600:]
    errors=(folder/'check.log').read_text('latin1')
    err=next(folder.glob('*.err'),None)
    w=Counter(re.findall(r'^\s*[A-Z]{2}\s+(W\d+)',err.read_text('latin1') if err else out,re.M))
    assert 'W228' not in w
    return dict(w)

# Arquivos comuns, cenários e validação
def run(root,exe):
    rev=root/'output/15_auditoria_metodologica'
    post=root/'output/16_revisao_pos_banca'
    hist=post/'ajuste_horario/Entradas_AERMOD_pre_rodada'
    dest=post/'nova_modelagem'
    stage=root/'temp/revisao_grade/verificacao'
    dest.mkdir(exist_ok=True)
    rec=receptors(root)
    before=json.loads((rev/'ADI_PM25_revisao.json').read_text('utf8'))
    corr=pd.read_csv(rev/'Correcao_ADI_PM25.csv')
    assert len(corr)==226 and corr.source_id.nunique()==18
    check=pd.read_csv(rev/'taxas_planilha_versus_ADI_revisado.csv')
    assert len(check)==2456 and check.coerente_0_1pct.all()
    corrections=corr.drop(columns=['memorial'])
    corrections.to_csv(dest/'Correcao_MP25.csv',index=False,sep=';',encoding='utf-8-sig')
    check.to_csv(dest/'Balanco_1228_fontes.csv',index=False,sep=';',encoding='utf-8-sig')
    report={'zflag_m':1.5,'receptores':len(rec),'inicio':'2021-01-01','fim':'2023-12-31','teste':'AERMOD 26135 RUNORNOT NOT','execucao_completa':False,'simulacoes':{}}
    for pol in ['PM10','PM25']:
        old=root/'adi_ado_sum'/(pol+'.ADI')
        src=rev/'PM25_Entrada_Revisada.ADI' if pol=='PM25' else old
        base=lines(src)
        pri=params(lines(old))
        par=params(base)
        assert_same(lines(old),base)
        typ={x[1]:x[2] for x in records(base,'LOCATION')}
        assert len(typ)==len(par)==(17885 if pol=='PM10' else 17887)
        diff={sid for sid in par if pri[sid]!=par[sid]}
        assert not records(base,'EMISFACT')
        if pol=='PM25':
            assert digest(old)==before['original_sha256'] and digest(src)==before['revised_sha256']
            assert diff==set(corr.expanded_id)
            for x in corr.itertuples():
                assert np.isclose(float(par[x.expanded_id][0]),x.new_native,rtol=1e-10,atol=1e-17)
        else: assert not diff
        base=conciliar_aex(base)
        hourly=[sid for line in records(base,'HOUREMIS') for sid in line[2:]]
        assert len(hourly)==len(set(hourly))==252 and not diff.intersection(hourly)
        emi=root/'output/12_houremiss/sensibilidade_WG_SCOF_1h/consolidado'/('HOUREMIS-MP'+pol[2:]+'-COMPLETO-2021-2024.EMI')
        common={'original.sfc':root/'houremiss/AERMET-3Y.SFC','original.pfl':root/'houremiss/AERMET-3Y.PFL','original.emi':emi}
        manifest=json.loads((hist/'manifesto_entradas.json').read_text('utf8'))[pol]
        hashes={k:digest(f) for k,f in common.items()}
        assert all(hashes[k]==manifest['arquivos_comuns'][k]['sha256'] for k in common)
        with emi.open('r',encoding='ascii') as h:assert set(next(h).split()[6] for _ in range(252))==set(hourly)
        ids=pd.read_csv(hist/pol/'A1_ajuste_atual/Taxas_horarias.csv',sep=';',usecols=['id_fonte','grupo'])
        membership=dict(zip(ids.id_fonte,ids.grupo))
        profiles=factors(hist,'A1_ajuste_atual',pol)
        assert set(profiles)==set(membership) and not set(hourly).intersection(profiles)
        assert len(profiles)==manifest['fontes_com_alteracao_A05_e_A1']
        for case,folder in [('A0','A0_base'),('A1','A1_ajuste_atual'),('A05','A05_meia_amplitude')]:
            ff=factors(hist,folder,pol)
            if case=='A0':assert not ff
            if case=='A05':
                assert set(ff)==set(profiles)
                assert all(abs((v+1)/2-u)<Decimal('0.000001') for sid,seq in ff.items() for u,v in zip(seq,profiles[sid]))
            key=case+'_'+pol
            d=dest/key
            d.mkdir(exist_ok=True)
            assert not (d/'aermod.out').exists() and not list((d/(pol+'.AD')).glob('*.POS'))
            (d/(pol+'.AD')).mkdir(exist_ok=True)
            writing(d/'receptores.rou',rec)
            for k,path in common.items():
                if not (d/k).is_file():shutil.copyfile(path,d/k)
                assert digest(d/k)==hashes[k]
            n=write_factors(d/'Taxas_horarias.csv',membership,typ,par,ff,pol)
            entry={'elementos':len(typ),'taxas_alteradas':len(diff),'HROFDY':len(ff),'grupos_perfil':n if ff else 0,'HOUREMIS':len(hourly),'AEX':len(hourly),'arquivos_comuns':hashes,'entradas':{}}
            for full in [True,False]:
                raw=build(base,pol,case,ff,full)
                assert params(raw)==par
                for k in ['LOCATION','AREAVERT','BUILDHGT','BUILDWID','BUILDLEN','XBADJ','YBADJ','SRCGROUP']:
                    assert records(raw,k)==records(base,k)
                default=full==(case!='A05')
                name='AERMOD.INP' if default else 'COMPLETO.INP' if full else 'COMPACTO.INP'
                writing(d/name,raw)
                if default:shutil.copyfile(d/name,d/(key+'.ADI'))
                q=stage/key/name.split('.')[0]
                q.mkdir(parents=True,exist_ok=True)
                (q/(pol+'.AD')).mkdir(exist_ok=True)
                for k in [*common,'receptores.rou']:
                    if not (q/k).exists():
                        try:(q/k).hardlink_to(d/k)
                        except OSError:shutil.copyfile(d/k,q/k)
                warns=verify(exe,q,raw)
                entry['entradas'][name]={'sha256':digest(d/name),'post':87 if full else 31,'plot':87,'avisos':warns}
                print(key,name,len(ff),'verificado',warns,flush=True)
            report['simulacoes'][key]=entry
            (dest/'Auditoria.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--raiz',type=Path,required=True)
    ap.add_argument('--exe',type=Path,required=True)
    args=ap.parse_args()
    run(args.raiz,args.exe)
