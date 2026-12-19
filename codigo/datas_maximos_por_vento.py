"""Identifica a coincidência entre os maiores valores diários gerais e por direção."""
# --raiz aponta ao projeto. O arquivo de cada fração traz receptor_id, event_code e concentration.
# Arquivos em cenario_geral e vento/analises_espaciais. O segundo também contém direction.
# A saída Datas.csv em vento/sintese_dissertacao conta os receptores por setor, fração e dia.
from pathlib import Path
import argparse
import pandas as pd

def datas(raiz):
    o=raiz/'output/16_revisao_pos_banca'
    destino=o/'vento/sintese_dissertacao'
    destino.mkdir(parents=True,exist_ok=True)
    linhas=[]
    for frac in ['PM25','PM10']:
        nome=f'{frac}_24h_receptores.csv'
        geral=pd.read_csv(o/'cenario_geral'/nome).set_index('receptor_id')
        por_vento=pd.read_csv(o/'vento/analises_espaciais'/nome)
        assert len(geral)==1008 and geral.index.is_unique
        for setor in ['N','NE','L','SE','S','SO','O','NO']:
            grupo=por_vento[por_vento.direction==setor].set_index('receptor_id')
            assert grupo.index.is_unique and set(grupo.index)==set(geral.index)
            base=geral.loc[grupo.index]
            coincide=grupo.event_code.eq(base.event_code)
            assert coincide.equals(grupo.concentration.sub(base.concentration).abs().le(1e-5))
            dia=pd.to_datetime((grupo.event_code//100).astype(str),format='%y%m%d')
            for data,mask in coincide.groupby(dia):
                linhas.append([frac,setor,data.date(),len(mask),int(mask.sum())])
    quadro=pd.DataFrame(linhas,columns=['fracao','setor','data','maximo_no_setor','maximo_no_trienio'])
    assert (quadro.groupby(['fracao','setor']).maximo_no_setor.sum()==1008).all()
    assert quadro.groupby('fracao').maximo_no_trienio.sum().to_dict()=={'PM10':434,'PM25':259}
    quadro.to_csv(destino/'Datas.csv',index=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raiz',type=Path,required=True)
    datas(parser.parse_args().raiz)
