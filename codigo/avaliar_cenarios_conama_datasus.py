# Entradas: zoneamento pós-banca (média anual observada), dias válidos por estação e estações elegíveis no triênio.
# SIM: ZIP oficial, campos codmunres, tipobito, dtobito, idade e causabas; passa-se o caminho na linha de comando.
# Saídas: tabelas de Conama 506/2024, reduções anuais e diárias, fração de sensibilidade para MP2,5 e agregados do SIM.
# Escopo: exposição observada 2023–2025 e recorte descritivo do SIM. Mantém separado o processamento de internações.
import argparse
import hashlib
import json
import zipfile

import numpy as np
import pandas as pd

from caminhos_congonhas import caminho

OUT = caminho("output/16_revisao_pos_banca/avaliacao_sanitaria")
LEVELS = ["PI-1", "PI-2", "PI-3", "PI-4", "PF"]
STANDARDS = {"PM10": {"anual": [40, 35, 30, 20, 15], "24h": [120, 100, 75, 50, 45]},
             "PM25": {"anual": [20, 17, 15, 10, 5], "24h": [60, 50, 37, 25, 15]}}


# Agregação residencial SIM
def mortality(filename):
    columns = ["codmunres", "tipobito", "dtobito", "idade", "causabas"]
    filtered = []
    with zipfile.ZipFile(filename) as container:
        member = next(n for n in container.namelist() if n.lower().endswith(".csv"))
        with container.open(member) as source:
            for block in pd.read_csv(source, sep=";", encoding="latin1", dtype=str, usecols=columns, chunksize=100000):
                residence = block.codmunres.isin(["311800", "3118007"])
                filtered.append(block[residence & block.tipobito.eq("2")])
    rows = pd.concat(filtered, ignore_index=True)
    age_code = pd.to_numeric(rows.idade, errors="coerce")
    unit = age_code // 100
    rows["idade_faixa"] = np.select(
        [unit.eq(4) & age_code.mod(100).ge(30) | unit.eq(5), unit.isin([0, 1, 2, 3, 4])],
        ["30 anos ou mais", "Menos de 30 anos"], default="Ignorada"
    )
    date = pd.to_datetime(rows.dtobito.str.zfill(8), format="%d%m%Y", errors="coerce")
    assert date.notna().all() and len(rows) > 0 and date.dt.year.nunique() == 1
    rows["ano"] = date.dt.year
    cause = rows.causabas.fillna("").str.upper()
    rows["grupo_causa"] = np.select(
        [cause.str.startswith("I"), cause.str.startswith("J"), cause.str.startswith(("S", "T", "V", "W", "X", "Y"))],
        ["Circulatórias", "Respiratórias", "Causas externas ou lesões"], default="Demais causas"
    )
    year = int(rows.ano.iloc[0])
    totals = rows.groupby(["ano", "idade_faixa"]).size().rename("obitos").reset_index()
    totals.to_csv(OUT/"SIM_totais_idade.csv", index=False)
    rows.groupby(["ano", "grupo_causa"]).size().rename("obitos").reset_index().to_csv(OUT/"SIM_contexto_causas.csv", index=False)
    rows.groupby(["ano", date.dt.month.rename("mes")]).size().rename("obitos").reset_index().to_csv(OUT/"SIM_serie_mensal.csv", index=False)
    return {"year": year, "municipality": "3118007", "deaths": len(rows),
            "deaths_age_30_plus": int(rows.idade_faixa.eq("30 anos ou mais").sum()),
            "age_missing": int(rows.idade_faixa.eq("Ignorada").sum()), "sha256": hashlib.file_digest(open(filename,"rb"),"sha256").hexdigest()}


# Cenários de concentração
def exposure():
    zones = pd.read_csv(caminho("output/16_revisao_pos_banca/zoneamento_pos_banca.csv"))
    stations = pd.read_csv(caminho("output/11_integracao/nova_modelagem/estacoes_trienio_atual.csv"))
    stations = stations.loc[stations.n_design_years.eq(3), ["station_id", "pollutant"]].drop_duplicates()
    daily = pd.read_csv(caminho("output/10_avaliacao_rede/series_diarias_estacoes.csv"))
    daily = daily[daily.valid_day & daily.year.between(2023, 2025)].merge(stations, validate="many_to_one")
    standards, annual, days = [], [], []
    for poll, targets in STANDARDS.items():
        for duration, values in targets.items():
            for level, target in zip(LEVELS, values, strict=True):
                standards.append({"poluente":poll, "media":duration,"etapa":level,"meta_ug_m3":target})
                if duration == "24h":
                    s = daily[daily.pollutant.eq(poll)].copy()
                    s["delta"] = (s.value-target).clip(lower=0)
                    r = s.groupby("station_id").delta.agg(dias_validos="size", dias_acima=lambda x:x.gt(0).sum(),
                                                         reducao_media_ug_m3="mean").reset_index()
                    days.append(r.assign(poluente=poll, etapa=level, meta_ug_m3=target))
                    continue
                data = zones[["zone_index", f"{poll}_ANN_monitor"]].copy()
                data = data.rename(columns={f"{poll}_ANN_monitor":"concentracao_anual_ug_m3"})
                data["delta_ug_m3"] = (data.concentracao_anual_ug_m3-target).clip(lower=0)
                if poll == "PM25":
                    for rr, suffix in [(1.08,"central"),(1.06,"inferior"),(1.11,"superior")]:
                        data[f"fracao_evitavel_pct_{suffix}"] = -100*np.expm1(-np.log(rr)/10*data.delta_ug_m3)
                annual.append(data.assign(poluente=poll, etapa=level, meta_ug_m3=target))
    pd.DataFrame(standards).to_csv(OUT/"referencias_conama_506.csv",index=False)
    a = pd.concat(annual,ignore_index=True)
    a.to_csv(OUT/"cenarios_anuais_zonas_monitoradas.csv",index=False)
    summary = a.groupby(["poluente", "etapa"]).agg(zonas_com_observacao=("delta_ug_m3","count"),
             zonas_com_reducao=("delta_ug_m3",lambda x:x.gt(0).sum()), fracao_central_max_pct=("fracao_evitavel_pct_central","max"))
    summary.to_csv(OUT/"resumo_anual.csv")
    pd.concat(days,ignore_index=True).to_csv(OUT/"cenarios_diarios_estacoes.csv",index=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sim-zip", required=True)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    audit = {"sim": mortality(args.sim_zip), "monitoramento": "2023–2025", "estagios": LEVELS,
             "funcao_cronica_pm25": "Pope et al. (2020), DOI 10.1016/j.envres.2019.108924",
             "sih": "Protocolo de viabilidade, sem série diária ou estimação de efeito publicada",
             "eventos_evitaveis": "Não calculados sem denominadores anuais compatíveis",
             "daily_counterfactual": "Teto por dia válido; não é teste de atendimento nem cálculo de efeito agudo"}
    exposure()
    (OUT/"auditoria.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf8")


if __name__ == "__main__":
    main()
