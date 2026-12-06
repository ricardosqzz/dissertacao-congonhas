"""Regiões propostas de gestão no suporte dos receptores."""
# Entrada: setores do Censo 2022, área urbanizada MapBiomas 2024, células de Voronoi,
# concentração, faixa de emissão e contribuições do cenário geral.
# Saída: classes nas células, contagens e áreas por papel, sensibilidade e interseção com o zoneamento.
import json

import geopandas as gpd
import numpy as np
import pandas as pd

from caminhos_congonhas import caminho
from classificar_gestao_ocupacao import ground_cover, LABELS

ROOT = caminho("output/16_revisao_pos_banca")
OUT = ROOT/"gestao_voronoi"
PERIODS = ("1h","24h","anual")
POLLS = ("PM10","PM25")
KEY = "receptor_id"


# Distribuição censitária nas células
def allocation(cells):
    source=caminho("output/06_censo_ibge/censo_setores_congonhas.gpkg")
    columns=["CD_SETOR_NORM","POP_TOTAL","DOM_PART_OCUP","SITUACAO","geometry"]
    sectors=gpd.read_file(source)[columns].to_crs(cells.crs)
    sectors=sectors[sectors.POP_TOTAL.gt(0)].copy()
    urban=ground_cover().query("cover == 24").to_crs(cells.crs).geometry.union_all()
    is_urban=sectors.SITUACAO.str.strip().str.lower().eq("urbana")
    built=sectors.geometry.intersection(urban)
    observed=built.area.gt(0)
    inferred=is_urban & sectors.DOM_PART_OCUP.gt(0) & ~observed
    eligible=sectors.loc[observed|inferred].copy()
    eligible.geometry=built.loc[eligible.index].where(observed.loc[eligible.index],eligible.geometry)
    overlap=gpd.overlay(cells[[KEY,"geometry"]],eligible,how="intersection",keep_geom_type=True)
    overlap["area"]=overlap.area
    overlap["weight"]=overlap.area/overlap.groupby("CD_SETOR_NORM").area.transform("sum")
    overlap["pop"]=overlap.POP_TOTAL*overlap.weight
    overlap["pop_urban"]=overlap["pop"].where(overlap.SITUACAO.str.strip().str.lower().eq("urbana"),0)
    census=overlap.groupby(KEY)[["pop","pop_urban"]].sum()
    used=sectors[sectors.CD_SETOR_NORM.isin(overlap.CD_SETOR_NORM)]
    if not np.isclose(census["pop"].sum(),used.POP_TOTAL.sum(),rtol=0,atol=.001):
        raise ValueError("Rateio não conservou o total dos setores com suporte")
    census=cells.merge(census,on=KEY,how="left",validate="one_to_one")
    census[["pop","pop_urban"]]=census[["pop","pop_urban"]].fillna(0)
    census["area_km2"]=census.area/1e6
    census["densidade_hab_km2"]=census["pop"]/census.area_km2
    meta={"pop_total_setores":int(sectors.POP_TOTAL.sum()),"pop_alocada":float(census["pop"].sum()),
          "pop_sem_suporte":int(sectors.POP_TOTAL.sum()-used.POP_TOTAL.sum()),
          "celulas_ocupadas":int(census["pop"].gt(0).sum()),
          "referencia":"mediana da densidade nas células com população de setor urbano alocada"}
    return census,meta


# Classes de gestão no suporte original
def roles(frame, threshold):
    sufficient=frame.quintile.notna() & frame.emission_band.notna()
    priority=frame.quintile.eq(5) & frame.densidade_hab_km2.ge(threshold)
    control=frame.emission_band.eq(5)
    low=frame.quintile.le(2)&frame.emission_band.le(2)
    labels=np.select([~sufficient,priority,control,low],
                     ["Informação insuficiente","Prioridade receptora","Controle de fontes","Menor impacto relativo"],
                     default="Acompanhamento")
    return labels,priority&sufficient,control&sufficient


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    cells=gpd.read_file(ROOT/"celulas_analise.gpkg")[[KEY,"geometry"]]
    zones=gpd.read_file(ROOT/"zoneamento_pos_banca.gpkg")[["zone_index","geometry"]].to_crs(cells.crs)
    support,audit=allocation(cells)
    urban=support[support.pop_urban.gt(0)].densidade_hab_km2
    cuts=urban.quantile([.25,.50,.75])
    threshold=cuts.loc[.5]
    cases,sens,abc=[],[],[]
    for period in PERIODS:
        for poll in POLLS:
            f=pd.read_csv(ROOT/"cenario_geral"/f"{poll}_{period}_receptores.csv")
            g=support.merge(f,on=KEY,how="left",validate="one_to_one")
            g["papel"],g["prioridade_receptora"],g["controle_concomitante"]=roles(g,threshold)
            g=g.rename(columns={"management":"papel_anterior"}).assign(poluente=poll,periodo=period)
            group_cols=[c for c in f if c.startswith("C_")]
            chosen=g[g.prioridade_receptora]
            values=chosen[group_cols].mul(chosen["pop"],axis=0).sum().rename_axis("grupo").sort_values(ascending=False)
            if values.sum()<=0:
                raise ValueError(f"Sem contribuição ponderável nos receptores prioritários: {poll}/{period}")
            frac=(100*values/values.sum()).rename("participacao_pct").reset_index()
            frac["grupo"]=frac.grupo.str.removeprefix("C_")
            frac["acumulada_pct"]=frac.participacao_pct.cumsum()
            frac["classe_abc"]=np.select([frac.acumulada_pct-frac.participacao_pct<80,
                                            frac.acumulada_pct-frac.participacao_pct<95],["A","B"],default="C")
            abc.append(frac.assign(poluente=poll,periodo=period))
            for quantile,cut in cuts.items():
                labels,priority,_=roles(g,cut)
                sens.append({"poluente":poll,"periodo":period,"quantil_de_densidade":quantile,
                             "densidade_min_hab_km2":cut,"prioridades":int(priority.sum()),
                             "pop_estimada_prioridades":g.loc[priority,"pop"].sum(),
                             "concordancia_pct":100*np.mean(labels==g.papel)})
            cases.append(g[[KEY,"geometry","poluente","periodo","area_km2","pop","pop_urban","densidade_hab_km2",
                            "quintile","emission_band","papel","papel_anterior","prioridade_receptora","controle_concomitante"]])
    result=gpd.GeoDataFrame(pd.concat(cases,ignore_index=True),crs=cells.crs)
    if result.duplicated([KEY,"poluente","periodo"]).any() or len(result)!=6*len(cells):
        raise ValueError("Classificação incompleta")
    result.to_file(OUT/"classificacao_celulas.gpkg",layer="papeis_gestao",driver="GPKG")
    result.drop(columns="geometry").to_csv(OUT/"classificacao_celulas.csv",index=False)
    result.groupby(["poluente","periodo","papel"]).agg(celulas=(KEY,"size"),area_km2=("area_km2","sum"),
            pop_estimada=("pop","sum")).reset_index().to_csv(OUT/"resumo_celulas.csv",index=False)
    pd.DataFrame(sens).to_csv(OUT/"sensibilidade_voronoi.csv",index=False)
    pd.concat(abc,ignore_index=True).to_csv(OUT/"ABC_voronoi.csv",index=False)
    product=gpd.overlay(cells,zones,how="intersection",keep_geom_type=True)
    product["area_intersecao_km2"]=product.area/1e6
    zonal=product.drop(columns="geometry").merge(result[[KEY,"poluente","periodo","papel"]],on=KEY)
    zonal=zonal.groupby(["zone_index","poluente","periodo","papel"]).area_intersecao_km2.sum().reset_index()
    zonal["pct_area_com_suporte"]=100*zonal.area_intersecao_km2/zonal.groupby(["zone_index","poluente","periodo"]).area_intersecao_km2.transform("sum")
    zonal.to_csv(OUT/"interseccao_por_zona.csv",index=False)
    audit.update(celulas=len(cells),zonas=len(zones),limiares_hab_km2={str(k):float(v) for k,v in cuts.items()},
                 contraste="referência inicial por célula, antes de introduzir densidade")
    (OUT/"auditoria.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),"utf8")
    print(json.dumps(audit,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()

