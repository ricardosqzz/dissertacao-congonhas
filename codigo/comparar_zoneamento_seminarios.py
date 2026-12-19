"""Confronta os 311 identificadores da triagem com as prioridades receptoras anuais."""
# --raiz contém output/11_integracao/nova_modelagem e output/16_revisao_pos_banca/gestao_voronoi.
# Chave zone_index, campos *_critico_preliminar, area_intersecao_km2 e pct_area_com_suporte.
# Saída Comparacao_seminarios_zonas.csv com área em m² e percentual de prioridade por fração.
from pathlib import Path
import argparse
import pandas as pd

def comparar(root):
    nn=root/'output/11_integracao/nova_modelagem'
    o=root/'output/16_revisao_pos_banca'
    wind=o/'vento/sintese_dissertacao'
    wind.mkdir(parents=True,exist_ok=True)
    z=pd.read_csv(nn/'zoneamento_avaliacao_atual.csv')
    reg=pd.read_csv(o/'gestao_voronoi/interseccao_por_zona.csv')
    test=[]
    for pol in ['PM25','PM10']:
        q=reg[(reg.poluente==pol)&(reg.periodo=='anual')]
        y=q.groupby('zone_index').area_intersecao_km2.sum()*1e6
        priority=q[q.papel=='Prioridade receptora'].set_index('zone_index').pct_area_com_suporte
        old=z.set_index('zone_index')[pol+'_critico_preliminar']
        a1=old.to_frame('triagem_seminarios').join(y.rename('area_com_suporte_m2')).join(priority.rename('pct_prioridade'))
        a1.loc[a1.area_com_suporte_m2.notna(),'pct_prioridade']=a1.loc[a1.area_com_suporte_m2.notna(),'pct_prioridade'].fillna(0.)
        a1['poluente']=pol
        a1['suporte_1m2']=a1.area_com_suporte_m2.ge(1)
        assert old.loc[priority.index].all()
        test.append(a1)
    pd.concat(test).to_csv(wind/'Comparacao_seminarios_zonas.csv',index=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raiz',type=Path,required=True)
    comparar(parser.parse_args().raiz)
