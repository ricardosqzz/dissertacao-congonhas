"""Verificações agregadas dos resultados territoriais e das comparações na rede."""
# Entradas na raiz indicada por --raiz. POST anuais (X,Y,C,ZFLAG), pares diários
# (station_id,date,observed,modelled), células (receptor_id,pop,quintile,papel).
# Saída em output/16_revisao_pos_banca/auditoria_editorial: síntese por poluente,
# cruzamento das prioridades, componentes urbanos e desempenho em dias comuns.
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd


def annual(folder, name):
    raw = pd.read_csv(folder / f"AN_G{name}.POS", sep=r"\s+", comment="*", header=None,
                      usecols=[0,1,2,5,8], names=["X","Y",name,"ZFLAG","year"])
    assert len(raw) == 1497 * 3 and raw.year.nunique() == 3
    assert not raw.duplicated(["X","Y","year"]).any() and raw.ZFLAG.nunique() == 1
    grouped = raw.groupby(["X","Y"])[name]
    assert grouped.size().eq(3).all()
    return grouped.mean(), float(raw.ZFLAG.iloc[0])


def audit(root):
    output = root / "output"
    base = output / "16_revisao_pos_banca"
    cells = pd.read_csv(base / "gestao_voronoi/classificacao_celulas.csv").query("periodo=='anual'")
    locations = pd.read_csv(base / "celulas_analise.csv").set_index("receptor_id")
    pairs = pd.read_csv(output / "15_auditoria_metodologica/revisao_cientifica/pares_diarios_estacoes_2021_2023.csv")
    results, priorities = {}, {}
    # Suporte espacial e fechamento dos subgrupos urbanos
    for pollutant, folder in (("PM10","PM10"),("PM25","PM2-5")):
        groups = ["ALL","URB","URB-VIA","URB-FER","URB-NUC"]
        series = [annual(root/"out-aermod"/folder, key) for key in groups]
        assert len({height for _,height in series}) == 1
        grid = pd.concat([v for v,_ in series], axis=1)
        current = cells[cells.poluente.eq(pollutant)].set_index("receptor_id").join(locations, validate="one_to_one")
        current = current.join(grid, on=["X","Y"], validate="one_to_one")
        assert len(current)==1008 and not current[groups].isna().any().any()
        assert np.allclose(current.ALL,current[pollutant+"_annual"],atol=1e-4,rtol=0)
        diff = (current.URB-current[groups[2:]].sum(axis=1)).abs().max()
        assert diff < 1e-4
        priority = current[current.prioridade_receptora]
        priorities[pollutant] = priority
        full = current[current.quintile.eq(5)]
        totals = priority[groups].multiply(priority["pop"],axis=0).sum()
        metrics = dict(zflag_m=series[0][1],urban_max_abs=float(diff),
                       priority_cells=len(priority),also_control=int(priority.controle_concomitante.sum()),
                       area_retained_pct=100*priority.area_km2.sum()/full.area_km2.sum(),
                       residents_retained_pct=100*priority["pop"].sum()/full["pop"].sum(),
                       shares_total_pct=(100*totals.iloc[1:]/totals.ALL).to_dict(),
                       shares_urban_pct=(100*totals.iloc[2:]/totals.URB).to_dict())
        # Ordenação das médias das estações sobre datas comuns
        daily = pairs[pairs.pollutant.eq(pollutant)].pivot(index="date",columns="station_id",values=["observed","modelled"]).dropna()
        means = daily.mean().unstack(0)
        def rho(z):
            return z.observed.rank().corr(z.modelled.rank())
        omitted = [rho(means.drop(k)) for k in means.index]
        metrics.update(days=len(daily),stations=len(means),spearman=rho(means),
                       omit_one_range=[min(omitted),max(omitted)],
                       observed_max_station=means.observed.idxmax(),modelled_max_station=means.modelled.idxmax())
        results[pollutant] = metrics
    # Concordância entre prioridades
    ids = priorities["PM10"].index.intersection(priorities["PM25"].index)
    common = priorities["PM10"].loc[ids]
    assert np.allclose(common["pop"], priorities["PM25"].loc[ids,"pop"])
    results["intersection"] = dict(cells=len(ids),area_km2=common.area_km2.sum(),residents=common["pop"].sum())
    path = base/"auditoria_editorial/Sintese_territorial.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(results,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print(path.read_text(encoding="utf8"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--raiz",type=Path,required=True)
    audit(cli.parse_args().raiz)
