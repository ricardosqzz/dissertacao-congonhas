"""Prepara a versão estática e, opcionalmente, o pacote offline do visualizador."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import shutil
import zipfile

from preparar_mapas_escuros import prepare_dark

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "visualizador"
TABLES = ROOT / "dados/gestao-ocupacao"
TARGET = ROOT / "_visualizador"
ASSETS = ("index.html", "dados.js", "README.md", "estilos.css", "tema.js", "perfis.js", "objetivos.js", "saude_modelos.js", "visualizador.js")
ROLES = ("Prioridade receptora", "Controle de fontes", "Acompanhamento",
         "Menor impacto relativo", "Informação insuficiente")
STAGES = ("PI-1", "PI-2", "PI-3", "PI-4", "PF")
TABLE_NAMES = (
    "Texto_internacoes_SIH_2018_2025.pdf", "SIH_totais_anuais.csv",
    "sih-associacao.webp", "sih-familias-circulatorias.webp", "sih-familias-respiratorias.webp", "sih-residuos-circulatorias.webp", "sih-residuos-respiratorias.webp", "sih-serie.webp", "sih-validacao.webp",
    "classificacao_zonas.csv", "resumo_por_uso.csv", "transicoes.csv",
    "sensibilidade.csv", "ABC_receptores_protegidos.csv", "resumo_anual.csv",
    "cenarios_diarios_estacoes.csv", "referencias_conama_506.csv", "SIM_totais_idade.csv",
    "SIM_serie_mensal.csv", "SIM_contexto_causas.csv", "Protocolo_DATASUS.md",
    "classificacao_celulas.csv", "resumo_celulas.csv", "sensibilidade_voronoi.csv",
    "ABC_voronoi.csv", "interseccao_por_zona.csv", "Cenarios_Andreao_Conama.csv", "Protocolo_Andreao_Conama.md",
    "regressao_mortalidade.csv", "mortalidade_serie_resumo_anual.csv", "RR_mortalidade_particulas.svg",
    "Metodo_serie_temporal.md", "Guia_modelos_sanitarios.md",
    "Comparacao_modelos_ajuste.csv", "Comparacao_modelos_validacao.csv", "Comparacao_modelos_GAM_diagnostico.csv",
    "Comparacao_modelos_series_mensais.csv",
    "resumo_diagnosticos.csv", "validacao_temporal.csv",
    "Saude_estatistica_descritiva.csv", "Saude_exploratoria_mensal.csv",
    "Monitoramento_quadrimestres_2018_2025.csv", "Triagem_Quadro_Conama_518.csv",
    *(f"{stem}.{ext}" for stem in ("Saude_exploracao_2018_2025", "Andreao_etapas_Conama") for ext in ("webp", "pdf")),
    "Fracao_conama_cobertura_4km.csv", "Fatores_ajuste.csv", "Validacao_ajuste.csv",
    "Nota_ajuste_horario.md",
    *(f"Conama_anual_{stage}.pdf" for stage in STAGES),
    *(f"Diagnostico_{stem}.{ext}" for stem in ("residuos","serie_historica","distribuicoes","validacao_temporal")
      for ext in ("webp","pdf")),
)


def csv_rows(name):
    with (TABLES / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def health_models():
    fit = csv_rows("Comparacao_modelos_ajuste.csv")
    validation = csv_rows("Comparacao_modelos_validacao.csv")
    month = csv_rows("Comparacao_modelos_series_mensais.csv")
    overview = {"guide": (TABLES / "Trecho_guia_modelos_sanitarios.html").read_text("utf8")}
    def number(row, key):
        return float(row[key]) if row[key] else None
    for pollutant in ("PM10","PM25"):
        select = [row for row in fit if row["poluente"] == pollutant]
        verify = [row for row in validation if row["poluente"] == pollutant]
        series = [row for row in month if row["poluente"] == pollutant]
        assert len(select) == 4 and {int(row["ano_teste"]) for row in verify} == set(range(2022, 2026))
        assert len(verify) == 16 and all(int(row["dias"]) >= 15 for row in series)
        overview[pollutant] = {
            "fit": [{"model":row["modelo"],"stable":row["estavel"]=="TRUE","days":int(row["dias"]),
                     "aic":number(row,"aic"),"rr":number(row,"rr"),"lo":number(row,"ic95_inf"),
                     "hi":number(row,"ic95_sup"),"alpha":number(row,"alpha")} for row in select],
            "validation": [{"model":row["modelo"],"year":int(row["ano_teste"]),"stable":row["estavel"]=="TRUE",
                            "deviance":number(row,"desvio_poisson"),"mae":number(row,"mae")} for row in verify],
            "monthly": [{"model":row["modelo"],"month":row["mes"],"phase":row["fase"],"stable":row["estavel"]=="TRUE",
                         "observed":round(float(row["observado"]),5),"fitted":round(float(row["estimado"]),5)}
                        for row in series],
        }
    return overview


def public_results():
    management = defaultdict(dict)
    cells = csv_rows("classificacao_celulas.csv")
    tests = csv_rows("sensibilidade_voronoi.csv")
    for period in ("anual", "24h", "1h"):
        for pollutant in ("PM10", "PM25"):
            selected = [r for r in cells if r["periodo"] == period and r["poluente"] == pollutant]
            assert len(selected) == len({r["receptor_id"] for r in selected}) == 1008
            counts = Counter(r["papel"] for r in selected)
            assert set(counts) <= set(ROLES)
            management[period][pollutant] = {
                "roles": counts,
                "area": {role:sum(float(r["area_km2"]) for r in selected if r["papel"] == role) for role in ROLES},
                "pop": sum(float(r["pop"]) for r in selected if r["prioridade_receptora"] == "True"),
                "changed": sum(r["papel"] != r["papel_anterior"] for r in selected),
                "overlap": sum(r["prioridade_receptora"] == r["controle_concomitante"] == "True" for r in selected),
                "min_agreement": min(float(r["concordancia_pct"]) for r in tests if
                                      r["periodo"] == period and r["poluente"] == pollutant),
            }

    targets = {(r["poluente"], r["etapa"]): float(r["meta_ug_m3"])
               for r in csv_rows("referencias_conama_506.csv") if r["media"] == "anual"}
    annual_source = {(r["poluente"], r["etapa"]): r for r in csv_rows("resumo_anual.csv")}
    daily_source = csv_rows("cenarios_diarios_estacoes.csv")
    annual, daily = [], []
    for pollutant in ("PM10", "PM25"):
        for stage in STAGES:
            r = annual_source[pollutant, stage]
            annual.append({"pollutant": pollutant, "stage": stage, "standard": targets[pollutant, stage],
                           "observed": int(r["zonas_com_observacao"]), "reduction": int(r["zonas_com_reducao"]),
                           "fraction": float(r["fracao_central_max_pct"]) if r["fracao_central_max_pct"] else None})
            selected = [d for d in daily_source if d["poluente"] == pollutant and d["etapa"] == stage]
            daily.append({"pollutant": pollutant, "stage": stage, "standard": float(selected[0]["meta_ug_m3"]),
                          "stations": len({d["station_id"] for d in selected}),
                          "valid": sum(int(d["dias_validos"]) for d in selected),
                          "exceed": sum(int(d["dias_acima"]) for d in selected)})
    mortality = [(r["idade_faixa"], int(r["obitos"])) for r in csv_rows("SIM_totais_idade.csv")]
    main = [r for r in csv_rows("regressao_mortalidade.csv") if r["modelo"] == "primario"]
    assert len(main) == 4
    epidemiology = [
        {"pollutant": r["poluente"], "endpoint": r["desfecho"], "days": int(r["dias"]),
         "events": int(r["obitos"]), "rr": float(r["rr"]),
         "lo": float(r["ic95_hac_inf"]), "hi": float(r["ic95_hac_sup"])}
        for r in main
    ]
    scenarios = csv_rows("Cenarios_Andreao_Conama.csv")
    assert len(scenarios) == 20
    benefits = [{"pollutant":r["poluente"],"duration":r["duracao"],"stage":r["etapa"],
                 "goal":float(r["meta_ug_m3"]),"count":float(r["evitaveis"]),
                 "lo":float(r["inferior_rr"]),"hi":float(r["superior_rr"]),
                 "coverage":float(r["cobertura_pct"])} for r in scenarios]
    spatial = csv_rows("Fracao_conama_cobertura_4km.csv")
    health_maps = []
    for pollutant in ("PM10","PM25"):
        for stage in STAGES:
            selected = [r for r in spatial if r["poluente"] == pollutant and r["etapa"] == stage]
            health_maps.append(dict(pollutant=pollutant,stage=stage,zones=len(selected),
                                    area=sum(float(r["area_elegivel_km2"]) for r in selected),
                                    max=max(float(r["fracao_pct"]) for r in selected)))
    adjustment = json.loads((TABLES/"Perfis_ajuste.json").read_text("utf8"))
    health_years = csv_rows("mortalidade_serie_resumo_anual.csv")
    assert [int(row["ano"]) for row in health_years] == list(range(2018, 2026))
    descriptive = [r for r in csv_rows("Saude_estatistica_descritiva.csv") if r["amostra"] == "Calendário"]
    episodes = defaultdict(Counter)
    for row in csv_rows("Triagem_Quadro_Conama_518.csv"):
        key = row["poluente"], row["nivel"], int(row["limite_ug_m3"])
        episodes[key].update(exceed=int(row["dias_acima"]), valid=int(row["dias_validos"]))
    return dict(healthModels=health_models(),healthMaps=health_maps,adjustment=adjustment,management=management, roles=ROLES, annual=annual, daily=daily, mortality=mortality, benefits=benefits,
                epidemiology=epidemiology, healthYears=health_years, healthDescriptive=descriptive,
                episodes=[dict(pol=p, level=l, limit=v, **counts) for (p,l,v), counts in episodes.items()],
                validation=[{"pollutant": r["poluente"], "year": r["ano_teste"],
                             "days": int(r["dias_teste"]), "delta": float(r["delta_dev_pct"])}
                            for r in csv_rows("validacao_temporal.csv")])


def prepare():
    TARGET.mkdir(exist_ok=True)
    volumes = sorted((SOURCE / "partes").glob("imagens-*.zip"))
    assert volumes, "Volumes de imagens não encontrados"
    for part in volumes:
        with zipfile.ZipFile(part) as archive:
            for item in archive.infolist():
                destination = (TARGET / item.filename).resolve()
                assert destination.is_relative_to(TARGET.resolve())
                assert item.filename.startswith("imagens/") and item.filename.endswith(".webp")
                assert item.file_size < 4_000_000, item.filename
            archive.extractall(TARGET)
    shutil.copytree(SOURCE / "imagens", TARGET / "imagens", dirs_exist_ok=True)
    for name in ASSETS:
        shutil.copy2(SOURCE / name, TARGET / name)
    data = json.loads((SOURCE / "catalogo.json").read_text(encoding="utf8"))
    assert sum(x["mode"] == "direcional" for x in data["catalog"]) == 144
    for item in data["catalog"]:
        assert (TARGET / item["src"]).is_file(), item["src"]
    dark = prepare_dark(TARGET,data["catalog"])
    payload = json.dumps(dict(public_results(),darkMaps=dark), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    (TARGET / "resultados.js").write_text("window.CONGONHAS_RESULTS="+payload+";\n", encoding="utf8")
    (TARGET / "dados").mkdir(exist_ok=True)
    for name in TABLE_NAMES:
        shutil.copy2(TABLES / name, TARGET / "dados" / name)
    print(f"Visualizador preparado com {len(data['catalog'])} figuras e as tabelas integradas.")
    return [*ASSETS, "resultados.js", *(x["src"] for x in data["catalog"]), *dark.values(), *("dados/"+x for x in TABLE_NAMES)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, help="Caminho do pacote opcional para uso sem conexão")
    options = parser.parse_args()
    names = prepare()
    if options.zip:
        temporary = options.zip.with_suffix(".tmp")
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in names:
                archive.write(TARGET / name, name)
        temporary.replace(options.zip)
