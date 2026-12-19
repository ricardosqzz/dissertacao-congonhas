"""Compare annual receptor selections at matched cell counts for the Congonhas manuscript."""
# Input --dados is the folder with classificacao_celulas.csv and indicadores_anuais_artigo.csv.
# receptor_id and poluente link cells to annual modelled means and the urban contribution.
# Optional --origem points to celulas_analise.csv to refresh the four input columns.
# Output --saida contains annual coverage, overlap and urban shares by selection rule.
import argparse
import csv
from pathlib import Path
from math import isfinite, fsum
from statistics import median

DEFAULT = Path(__file__).resolve().parents[1] / "dados" / "gestao-ocupacao"
POLS = ("PM10", "PM25")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def run(folder, origin, output):
    # Annual model inputs
    annual = folder / "indicadores_anuais_artigo.csv"
    if origin is not None:
        fields = ["receptor_id"] + [p + k for p in POLS for k in ("_annual", "_share_URB")]
        source = [{k: row[k] for k in fields} for row in read_csv(origin)]
    else:
        source = read_csv(annual)
    locations = {int(x["receptor_id"]): x for x in source}
    check(len(locations) == len(source) == 1008, "Annual records must be unique")
    cells = [x for x in read_csv(folder / "classificacao_celulas.csv") if x["periodo"] == "anual"]
    results = []
    for pol in POLS:
        rows = [x for x in cells if x["poluente"] == pol]
        data = {int(x["receptor_id"]): x for x in rows}
        check(len(rows) == len(data) and set(locations) == set(data), f"{pol} receptor ID mismatch")
        column = lambda field: {i: float(x[field]) for i, x in data.items()}
        pop, area = column("pop"), column("area_km2")
        density = column("densidade_hab_km2")
        urban = column("pop_urban")
        conc = {i: float(x[pol + "_annual"]) for i, x in locations.items()}
        share = {i: float(x[pol + "_share_URB"]) for i, x in locations.items()}
        for series in (pop, area, density, urban, conc, share):
            check(all(isfinite(v) and v >= 0 for v in series.values()), "Invalid numeric inputs")
        check(min(area.values()) > 0 and max(share.values()) <= 100.001, "Check units")
        check(all(abs(pop[i]/area[i] - density[i]) < 1e-6 for i in data), "Cell area mismatch")

        # Density screen and equal-count selection
        threshold = median(density[i] for i in data if urban[i] > 0)
        upper = {i for i, x in data.items() if x["quintile"] == "5"}
        selected = {i for i in upper if density[i] >= threshold}
        check(selected == {i for i, x in data.items() if x["prioridade_receptora"] == "True"}, "Density mismatch")
        order = sorted(data, key=lambda i: (-conc[i], i))
        n = len(selected)
        check(0 < n < len(upper) and set(order[:len(upper)]) == upper, "Inconsistent quintile")
        check(conc[order[n-1]] > conc[order[n]], "Tie at rank cutoff requires explicit handling")
        by_rank = set(order[:n])

        # Coverage and population-weighted urban share
        total = fsum(pop[i] for i in upper)
        for rule, ids in (("upper_quintile", upper), ("highest_concentrations", by_rank), ("density_within_quintile", selected)):
            count = fsum(pop[i] for i in ids)
            denom = fsum(pop[i] * conc[i] for i in ids)
            check(denom > 0 and total > 0, "Non-positive denominator")
            results.append(dict(pollutant=pol, selection=rule, cells=len(ids),
                                km2=fsum(area[i] for i in ids), allocated_residents=count,
                                pct_of_upper_quintile_residents=100*count/total,
                                overlap_with_density_cells=len(ids & selected),
                                cells_without_allocated_population=sum(pop[i] == 0 for i in ids),
                                median_modelled_ug_m3=median(conc[i] for i in ids),
                                population_weighted_urban_pct=fsum(pop[i]*conc[i]*share[i] for i in ids)/denom))
    if origin is not None:
        write_csv(annual, source)
    write_csv(output or folder / "comparacao_prioridades_artigo.csv", results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dados", type=Path, default=DEFAULT)
    parser.add_argument("--origem", type=Path)
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    run(args.dados, args.origem, args.saida)
