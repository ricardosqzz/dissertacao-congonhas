# Caminhos: CONGONHAS_PROJECT_ROOT/codigo/caminhos_projeto.json; usar saída separada do diagnóstico histórico.
# Entradas: zoneamento_pos_banca (zone_index, sigla), celulas_analise (receptor_id), cenário geral anual e inventário alocado.
# Ocupação: MapBiomas 2024 (24 área urbanizada, 30 mineração), população dasimétrica 2022 (presença, confiança e rural).
# Saídas: CSV e GPKG das 311 zonas, ABC das parcelas receptoras, transições, sensibilidade, auditoria e encartes.
from itertools import product
import json
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import shapes
from shapely.geometry import shape

from caminhos_congonhas import caminho

ROOT = caminho("output/16_revisao_pos_banca")
OUT = ROOT / "gestao_ocupacao"
POLLS = ["PM10", "PM25"]
PLANNED = {"ZPR", "ZM1", "ZM2", "ZC", "ZEIS1", "ZEIS2", "ZMIS"}
PRODUCTIVE = {"ZI", "ZIC", "ZMIN-r", "ZMIN-u"}
LABELS = {
    "Prioridade receptora": "#9a334d",
    "Controle de fontes": "#b66d2b",
    "Acompanhamento": "#537c9d",
    "Menor impacto relativo": "#578672",
    "Informação insuficiente": "#cbd0d1",
}


# Sobreposição da ocupação observada
def ground_cover():
    filename = caminho("uso_terra/mapbiomas-brazil-collection-101-congonhas-2024.tif")
    with rasterio.open(filename) as raster:
        data = raster.read(1, masked=True)
        mask = (~np.ma.getmaskarray(data)) & np.isin(data.data, [24, 30])
        features = [
            {"cover": int(label), "geometry": shape(geometry)}
            for geometry, label in shapes(data.data.astype("int16"), mask=mask, transform=raster.transform)
        ]
        return gpd.GeoDataFrame(features, crs=raster.crs).to_crs(31983)


def prepare_support():
    zones = gpd.read_file(ROOT / "zoneamento_pos_banca.gpkg")[["zone_index", "sigla", "nome", "geometry"]]
    population = pd.read_csv(caminho("output/06_censo_ibge/censo_populacao_validada_por_zoneamento.csv"))
    zones = zones.merge(population[["zone_index", "pop_estimada", "pop_rural_confirmada", "pop_presenca",
                                   "pop_confianca"]], validate="one_to_one")
    zones["area_m2"] = zones.area
    zones["uso_previsto"] = np.select(
        [zones.sigla.isin(PLANNED), zones.sigla.isin(PRODUCTIVE)],
        ["Receptor residencial ou misto", "Produtivo industrial ou minerário"],
        default="Rural, cultural ou ambiental",
    )
    cells = gpd.read_file(ROOT / "celulas_analise.gpkg")[["receptor_id", "geometry"]]
    fragments = gpd.overlay(zones[["zone_index", "geometry"]], cells, how="intersection", keep_geom_type=True)
    fragments["fragment_m2"] = fragments.area
    cover = ground_cover()
    used = gpd.overlay(fragments[["zone_index", "receptor_id", "geometry"]], cover, how="intersection")
    used["cover_m2"] = used.area
    cover_areas = used.groupby(["zone_index", "receptor_id", "cover"]).cover_m2.sum().unstack(fill_value=0)
    cover_areas = cover_areas.rename(columns={24: "urban_m2", 30: "mining_m2"}).reset_index()
    fragments = fragments.merge(cover_areas, how="left", on=["zone_index", "receptor_id"])
    fragments[["urban_m2", "mining_m2"]] = fragments[["urban_m2", "mining_m2"]].fillna(0)
    fragments["cell_m2"] = fragments.receptor_id.map(cells.set_index("receptor_id").area)
    return zones, fragments.drop(columns="geometry")


# Indicadores, contribuições e classes
def assignment(table, q5_share, urban_m2, control_share):
    high = table.q5_area_pct.ge(q5_share)
    lived = table.pop_presenca.eq("sim")
    urban_hit = table.urban_q5_m2.ge(urban_m2) & table.urban_q5_share_pct.ge(q5_share)
    priority = lived & (urban_hit | (high & table.pop_rural_confirmada.ge(1)))
    control = table.high_emission_share_pct.ge(20) & table.local_group_share_priority_pct.ge(control_share)
    lower = (
        table.q12_area_pct.ge(50) & (table.q5_area_pct <= 5) &
        (table.high_emission_share_pct < 20) & ~table.uso_previsto.eq("Receptor residencial ou misto") &
        table.pop_estimada.notna() & ~table.pop_presenca.eq("incerta")
    )
    insufficient = table.coverage_pct.fillna(0).lt(99.0) | (table.area_m2 < 1)
    role = np.select([insufficient, priority, control, lower],
                     ["Informação insuficiente", "Prioridade receptora", "Controle de fontes", "Menor impacto relativo"],
                     default="Acompanhamento")
    return role, priority & ~insufficient, control & ~insufficient


def evaluate(zones, fragments, pollutant, period="anual"):
    data = pd.read_csv(ROOT / "cenario_geral" / f"{pollutant}_{period}_receptores.csv")
    group_cols = [col for col in data if col.startswith("C_")]
    f = fragments.merge(data[["receptor_id", "quintile", "emission_band", "concentration", *group_cols]],
                        validate="many_to_one")
    high = f.quintile.eq(5)
    f["q5_m2"] = f.fragment_m2.where(high, 0)
    f["q12_m2"] = f.fragment_m2.where(f.quintile.le(2), 0)
    f["urban_q5_m2"] = f.urban_m2.where(high, 0)
    f["high_emission_m2"] = f.fragment_m2.where(f.emission_band.eq(5), 0)
    cols = ["fragment_m2", "urban_m2", "mining_m2", "q5_m2", "q12_m2", "urban_q5_m2", "high_emission_m2"]
    table = zones.merge(f.groupby("zone_index")[cols].sum(), left_on="zone_index", right_index=True, how="left")
    table[cols] = table[cols].fillna(0)
    for numerator, denominator, key in [
        ("fragment_m2", "area_m2", "coverage_pct"), ("q5_m2", "fragment_m2", "q5_area_pct"),
        ("q12_m2", "fragment_m2", "q12_area_pct"), ("urban_q5_m2", "urban_m2", "urban_q5_share_pct"),
        ("high_emission_m2", "fragment_m2", "high_emission_share_pct"),
    ]:
        table[key] = 100 * table[numerator] / table[denominator].replace(0, np.nan)
    table["local_group_share_priority_pct"] = 0.0
    _, receivers, _ = assignment(table, 25, 900, 10)
    # As contribuições são ponderadas apenas nas parcelas Q5 das zonas prioritárias.
    selected = f[f.zone_index.isin(table.loc[receivers, "zone_index"]) & high].copy()
    selected["weight"] = np.where(selected.groupby("zone_index").urban_q5_m2.transform("sum") >= 900,
                                  selected.urban_q5_m2, selected.q5_m2)
    pooled = selected[group_cols].multiply(selected.weight, axis=0).sum()
    total = pooled.sum()
    shares = pd.Series(0.0, index=pooled.index) if not total else 100 * pooled / total
    shares.index = shares.index.str.removeprefix("C_")
    mass = pd.read_csv(ROOT / f"{pollutant}_fontes_celulas.csv").groupby(["receptor_id", "group_id"]).mass_tpy.sum().reset_index()
    merged = f[["zone_index", "receptor_id", "fragment_m2", "cell_m2"]].merge(mass, on="receptor_id")
    merged["mass_tpy"] *= merged.fragment_m2 / merged.cell_m2
    mass_by = merged.groupby(["zone_index", "group_id"]).mass_tpy.sum().reset_index()
    mass_by = mass_by[mass_by.mass_tpy.gt(0)]
    mass_by["share_of_protected_q5_pct"] = mass_by.group_id.map(shares).fillna(0)
    relevant = mass_by.sort_values(["share_of_protected_q5_pct", "mass_tpy"], ascending=False).drop_duplicates("zone_index")
    table["local_group_share_priority_pct"] = table.zone_index.map(relevant.set_index("zone_index").share_of_protected_q5_pct).fillna(0)
    table["grupo_vinculado"] = table.zone_index.map(relevant.set_index("zone_index").group_id)
    table["mass_local_tpy"] = table.zone_index.map(mass_by.groupby("zone_index").mass_tpy.sum()).fillna(0)
    table["papel"], table["prioridade_receptora"], table["controle_concomitante"] = assignment(table, 25, 900, 10)
    table["uso_sensivel_previsto_q5"] = table.uso_previsto.eq("Receptor residencial ou misto") & table.q5_area_pct.ge(25)
    table.loc[table.uso_sensivel_previsto_q5 & table.papel.eq("Menor impacto relativo"), "papel"] = "Acompanhamento"
    old = pd.read_csv(ROOT / "cenario_geral/zoneamento_geral.csv")
    old = old[old.pollutant.eq(pollutant) & old.period.eq(period)].set_index("zone_index")
    table["regra_p80_anterior"] = table.zone_index.map(old.Q5_area_pct.ge(25))
    table["quintil_area_dominante"] = table.zone_index.map(old[[f"Q{i}_area_pct" for i in range(1, 6)]].idxmax(axis=1).str[:2])
    table["papel_area_anterior"] = table.zone_index.map(old[[f"management_{key}_pct" for key in list(LABELS)[:-1]]]
                                                        .idxmax(axis=1).str.removeprefix("management_").str.removesuffix("_pct"))
    table["poluente"], table["periodo"] = pollutant, period
    changes = []
    for spatial_cut, minimum_urban, group_cut in product([10, 25, 50], [450, 900, 1800], [5, 10, 20]):
        alt, _, _ = assignment(table, spatial_cut, minimum_urban, group_cut)
        changes.append({"poluente": pollutant, "periodo": period, "Q5_pct": spatial_cut, "urban_m2": minimum_urban,
                        "group_pct": group_cut, "concordancia_pct": 100*np.mean(table.papel.eq(alt)),
                        **{key: int(sum(alt == key)) for key in LABELS}})
    weights = shares.sort_values(ascending=False)
    abc = weights.rename_axis("grupo").rename("participacao_pct").reset_index()
    abc["acumulada_pct"] = abc.participacao_pct.cumsum()
    abc["classe_abc"] = np.select([abc.acumulada_pct-abc.participacao_pct < 80,
                                   abc.acumulada_pct-abc.participacao_pct < 95], ["A", "B"], default="C")
    abc["poluente"], abc["periodo"] = pollutant, period
    return table, pd.DataFrame(changes), abc


# Saídas e encarte original
def main():
    OUT.mkdir(exist_ok=True, parents=True)
    zones, fragments = prepare_support()
    cases = [evaluate(zones, fragments, p, t) for t in ["anual", "24h", "1h"] for p in POLLS]
    result = gpd.GeoDataFrame(pd.concat([x[0] for x in cases], ignore_index=True), crs=zones.crs)
    assert result.groupby(["poluente", "periodo"]).zone_index.nunique().eq(311).all()
    assert not result.duplicated(["poluente", "periodo", "zone_index"]).any()
    assert result.papel.notna().all() and result.geometry.is_valid.all()
    csv = result.drop(columns="geometry")
    csv.to_csv(OUT / "classificacao_zonas.csv", index=False)
    csv.groupby(["poluente","periodo","papel_area_anterior","papel"]).size().rename("zonas").reset_index().to_csv(OUT/"transicoes.csv",index=False)
    csv.groupby(["poluente","periodo","uso_previsto","papel"]).agg(zonas=("zone_index","size"),area_km2=("area_m2",lambda x:x.sum()/1e6),pop_estimativa=("pop_estimada",lambda x:x.sum(min_count=1))).reset_index().to_csv(OUT/"resumo_por_uso.csv",index=False)
    pd.concat([x[1] for x in cases]).to_csv(OUT/"sensibilidade.csv",index=False)
    pd.concat([x[2] for x in cases]).to_csv(OUT/"ABC_receptores_protegidos.csv",index=False)
    result.to_file(OUT/"classificacao_zonas.gpkg",layer="papeis_gestao",driver="GPKG")
    audit = {"casos": 6, "zonas_por_caso": 311, "occupancy": "Censo 2022 com evidência e MapBiomas 2024",
             "thresholds_reference": {"q5_pct":25,"urban_m2":900,"high_emission_area_pct":20,"group_to_receptors_pct":10},
             "annual_reference": True, "new_aermod_run": False, "attribution": "Grupo agregado, sem vínculo à fonte individual"}
    (OUT/"auditoria.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf8")
    if os.environ.get("CONGONHAS_ZONING_MAPS") == "1":
        import cartografia_apendices as cart
        cart.OUT = OUT
        extent = json.loads(caminho("output/11_integracao/apendices/resumo_figuras.json").read_text("utf8"))["bounds_degrees"]
        muni = gpd.GeoDataFrame(geometry=[zones.geometry.union_all()],crs=zones.crs)
        for period, title in [("anual","Média anual trienal"),("24h","Máximos de 24 h"),("1h","Máximos de 1 h")]:
            pair = [result[result.poluente.eq(p)&result.periodo.eq(period)] for p in POLLS]
            cart.render(zones,muni,["papel"]*2,"Gestao_"+period,["MP₁₀","MP₂,₅"],"",extent,
                        panel_layers=pair,zone_layer=zones,palette=LABELS,legend_categories=list(LABELS),
                        filename="Gestao_"+period,figure_title=title+" · Gestão por ocupação e contribuição",png_dpi=350)


if __name__ == "__main__":
    main()
