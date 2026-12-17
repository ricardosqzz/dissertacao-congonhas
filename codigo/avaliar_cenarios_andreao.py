"""Contrafactuais de mortalidade por etapa da Resolução Conama 506/2024."""
# Entradas: SIM_2024.zip (residência, tipo de óbito, idade, causa básica, data);
# estimativa municipal IBGE 2024; população por zona; exposição anual observada;
# extrato congelado da série diária validada de 2024 (PM10_ref e PM25_ref).
# Saídas: cenários anuais/diários agregados, balanço da população e auditoria.
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

from avaliar_cenarios_conama_datasus import LEVELS, STANDARDS
from caminhos_congonhas import caminho

OUT = caminho("output/16_revisao_pos_banca/avaliacao_sanitaria")
BASE = 2024
SOURCES = {
    ("anual","PM10"): ((1.04,1.03,1.06),"causas não externas, 30 anos ou mais","Chen e Hoek (2020)"),
    ("anual","PM25"): ((1.08,1.06,1.11),"todas as causas, 30 anos ou mais","Pope et al. (2020)"),
    ("24h","PM10"): ((1.0044,1.0039,1.0050),"causas não externas, todas as idades","Liu et al. (2019)"),
    ("24h","PM25"): ((1.0068,1.0059,1.0077),"causas não externas, todas as idades","Liu et al. (2019)"),
}


# Numerador e denominador
def mortality(path):
    with zipfile.ZipFile(path) as z:
        member,=[name for name in z.namelist() if name.lower().endswith(".csv")]
        with z.open(member) as data:
            chunks=pd.read_csv(data,sep=";",encoding="latin1",dtype=str,chunksize=200_000,
                usecols=lambda c:c.lower() in {"codmunres","tipobito","dtobito","idade","causabas"})
            rows=[]
            for f in chunks:
                f.columns=f.columns.str.lower()
                rows.append(f[f.codmunres.isin(["311800","3118007"]) & f.tipobito.eq("2")])
    data=pd.concat(rows)
    year=pd.to_datetime(data.dtobito.str.zfill(8),format="%d%m%Y",errors="coerce").dt.year
    data=data[year.eq(BASE)]
    age=pd.to_numeric(data.idade,errors="coerce")
    adult=(age//100).eq(5) | ((age//100).eq(4) & age.mod(100).ge(30))
    natural=data.causabas.str.strip().str.upper().str.fullmatch(r"[A-RU][0-9]{2}[0-9A-Z]?",na=False)
    return {"natural_all":int(natural.sum()),"natural_ge30":int((natural & adult).sum()),
            "all_ge30":int(adult.sum()),"all":len(data)}


def avoid(fraction_rr, change, baseline):
    return float((baseline*(-np.expm1(-np.log(fraction_rr)*change/10))).sum())


# Comparação anual e teto de cada dia na janela de dois dias
def scenarios(pop_path,ibge_path,yearly_path,daily_path,deaths):
    pop=pd.read_csv(pop_path)[["zone_index","pop_total","pop_ge30"]]
    ibge=json.loads(ibge_path.read_text("utf8"))
    municipality=int(next(r["V"] for r in ibge if r["D3C"]==str(BASE)))
    pop30=municipality*pop.pop_ge30.sum()/pop.pop_total.sum()
    pop["pop30_est_2024"]=pop30*pop.pop_ge30/pop.pop_ge30.sum()
    annual=pd.read_csv(yearly_path).merge(pop[["zone_index","pop30_est_2024"]],on="zone_index",validate="many_to_one")
    daily=pd.read_csv(daily_path,parse_dates=["data"],index_col="data")
    cal=daily.reindex(pd.date_range(f"{BASE-1}-12-31",f"{BASE}-12-31"))
    days_in_year=int(sum(cal.index.year==BASE))
    records=[]
    for pol in ("PM10","PM25"):
        for duration in ("anual","24h"):
            rr,endpoint,source=SOURCES[duration,pol]
            for stage,goal in zip(LEVELS,STANDARDS[pol][duration],strict=True):
                if duration=="anual":
                    mask=annual.poluente.eq(pol)&annual.etapa.eq(stage)
                    group=annual.loc[mask].dropna(subset=["delta_ug_m3","pop30_est_2024"])
                    n=deaths["natural_ge30" if pol=="PM10" else "all_ge30"]
                    support=float(group.pop30_est_2024.sum())
                    baseline=n*group.pop30_est_2024/pop30
                    delta=group.delta_ug_m3
                    coverage=100*support/pop30
                    unit="residentes de 30+"
                else:
                    original=cal[f"{pol}_ref"]
                    change=(original-original.clip(upper=goal)).rolling(2,min_periods=2).mean()
                    delta=change[change.index.year==BASE].dropna()
                    n=deaths["natural_all"]
                    support=float(len(delta))
                    coverage=100*support/days_in_year
                    baseline=n/days_in_year
                    unit="pares diários elegíveis"
                central,lo,hi=[avoid(v,delta,baseline) for v in rr]
                records.append(dict(poluente=pol,duracao=duration,etapa=stage,meta_ug_m3=goal,
                    desfecho=endpoint,função=source,ano_basal=BASE,obitos_basais_municipio=n,
                    suporte=support,unidade_suporte=unit,cobertura_pct=coverage,evitaveis=central,
                    inferior_rr=lo,superior_rr=hi))
    return pd.DataFrame(records),dict(pop_2024=municipality,pop_30mais_estimada=pop30,obitos_sim=deaths)



# Dias coincidentes na rede de referência
def rede_andreao(path):
    raw=pd.read_csv(path,parse_dates=['date'])
    raw=raw.loc[raw.valid_day & raw.date.dt.year.between(2019,2024)]
    net=['basilica','lobo-leite','matriz']
    cal=pd.date_range('2023-12-31','2024-12-31',name='data')
    table=pd.DataFrame(index=cal)
    for pol in ['PM10','PM25']:
        vals=raw.loc[raw.pollutant.eq(pol) & raw.station_id.isin(net)]
        daily=vals.pivot(index='date',columns='station_id',values='value')[net]
        common=daily.dropna()
        if common.empty:
            raise ValueError(f'Não há dias simultâneos para {pol}.')
        correction=common.mean()-common.mean().mean()
        ref=daily.sub(correction).mean(axis=1).where(daily.count(axis=1).ge(2))
        table[pol+'_ref']=ref.reindex(cal)
    return table


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sim",type=Path,default=caminho("saude/datasus_sim/SIM_2024.zip"))
    p.add_argument("--pop",type=Path,default=caminho("output/06_censo_ibge/censo_populacao_por_zoneamento.csv"))
    p.add_argument("--ibge",type=Path,default=caminho("saude/datasus/populacao/Estimativa_IBGE_2024_2025.json"))
    p.add_argument("--anual",type=Path,default=OUT/"cenarios_anuais_zonas_monitoradas.csv")
    p.add_argument("--reconstruir",type=Path,help="CSV de estações com date, valid_day, station_id, pollutant, value. Reconstitui a série de referência na pasta de saída.")
    p.add_argument("--diario",type=Path,default=OUT/"Exposicao_Andreao_2024.csv")
    p.add_argument("--saida",type=Path,default=OUT)
    a=p.parse_args()
    if a.reconstruir:
        a.saida.mkdir(parents=True,exist_ok=True)
        a.diario=a.saida/"Exposicao_Andreao_2024.csv"
        rede_andreao(a.reconstruir).to_csv(a.diario)
    data,meta=scenarios(a.pop,a.ibge,a.anual,a.diario,mortality(a.sim))
    assert len(data)==20 and data.groupby(["poluente","duracao"]).evitaveis.apply(lambda x:x.is_monotonic_increasing).all()
    a.saida.mkdir(parents=True,exist_ok=True)
    data.to_csv(a.saida/"Cenarios_Andreao_Conama.csv",index=False,float_format="%.8g")
    with a.sim.open("rb") as stream:
        meta["SIM_2024_sha256"]=hashlib.file_digest(stream,"sha256").hexdigest()
    meta.update(exposicao_anual="média observada atribuída às zonas, 2023–2025",
        exposicao_24h="pares observados de 2024, com teto aplicado antes da média de dois dias",
        intervalos="somente variação do risco relativo da literatura",sem_adicao_entre_cenarios=True)
    (a.saida/"Auditoria_Andreao_Conama.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),"utf8")
    print(data[["poluente","duracao","etapa","cobertura_pct","evitaveis"]].to_string(index=False))


if __name__=="__main__":
    main()

