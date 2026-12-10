"""Produz estatísticas exploratórias e figuras agregadas da avaliação sanitária."""
# Entradas: série ligada local (contagens, exposições e meteorologia), médias por
# estação (station_id, pollutant, n_hours, value) e cenários de Andreão (etapa/RR).
# Saídas: disponibilidade, descritiva, séries mensais e triagem de episódios em CSV
# e figuras SVG, WebP e PDF. Nenhum registro individual compõe esses produtos.
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

from caminhos_congonhas import caminho


ROOT = "output/16_revisao_pos_banca/avaliacao_sanitaria"
POLS = {"PM10": "MP₁₀", "PM25": "MP₂,₅"}
COLORS = {"PM10": "#31698a", "PM25": "#208479"}
LIMITS = {"PM10": (100, 200, 300), "PM25": (50, 105, 150)}
LEVELS = ("Atenção", "Alerta", "Emergência")


def save_plot(fig, output, stem):
    for ext in ("svg", "pdf", "webp"):
        options = {"dpi": 165, "pil_kwargs": {"quality": 93}} if ext == "webp" else {}
        fig.savefig(output / f"{stem}.{ext}", facecolor="white", **options)
    plt.close(fig)


# Cobertura em horas, dias e quadrimestres
def coverage_and_episodes(observation, linked, out):
    observation = observation[observation.date.dt.year.between(linked.index.year.min(), linked.index.year.max())].copy()
    observation["valido"] = observation.n_hours.ge(16) & observation.value.notna()
    assert observation.valido.eq(observation.valid_day).all(), "Divergência no Quadro 16 do MMA"
    observation["ano"] = observation.date.dt.year
    observation["quadrimestre"] = (observation.date.dt.month - 1) // 4 + 1
    keys = ["station_id", "pollutant", "ano", "quadrimestre"]
    coverage = observation.groupby(keys).valido.agg(dias_validos="sum", dias_esperados="size").reset_index()
    coverage["percentual"] = 100 * coverage.dias_validos / coverage.dias_esperados
    coverage["ano_representativo"] = coverage.groupby(keys[:-1]).percentual.transform("min").ge(50)
    coverage.to_csv(out / "Monitoramento_quadrimestres_2018_2025.csv", index=False, float_format="%.4f")

    rows = []
    for pol, limits in LIMITS.items():
        valid = observation[observation.pollutant.eq(pol) & observation.valido]
        for (station, year), part in valid.groupby(["station_id", "ano"]):
            for level, limit in zip(LEVELS, limits, strict=True):
                rows.append(dict(estacao=station, poluente=pol, ano=year, nivel=level, limite_ug_m3=limit,
                                 dias_validos=len(part), dias_acima=int(part.value.gt(limit).sum())))
    episodes = pd.DataFrame(rows)
    episodes.to_csv(out / "Triagem_Quadro_Conama_518.csv", index=False)
    return episodes


# Descritiva do calendário e das amostras analíticas
def describe(linked, out):
    variables = {
        "Óbitos por causas não externas": "nao_externas", "Óbitos circulatórios e respiratórios": "cardiorrespiratorias",
        "MP₁₀ diário (µg/m³)": "PM10_ref", "MP₂,₅ diário (µg/m³)": "PM25_ref",
        "MP₁₀ lag 0–1 (µg/m³)": "PM10_lag01", "MP₂,₅ lag 0–1 (µg/m³)": "PM25_lag01",
        "Temperatura lag 0–3 (°C)": "temperatura", "Umidade lag 0–3 (%)": "umidade",
    }
    samples = {"Calendário": linked}
    for pol, display in POLS.items():
        samples[f"Amostra {display}"] = linked.dropna(subset=[f"{pol}_lag01", "temperatura", "umidade"])
    rows = []
    for label, d in samples.items():
        for name, key in variables.items():
            x = d[key].dropna()
            rows.append(dict(amostra=label, variavel=name, n=len(x), ausentes=len(d)-len(x),
                             media=x.mean(), dp=x.std(), variancia=x.var(), mediana=x.median(),
                             p25=x.quantile(.25), p75=x.quantile(.75), p98=x.quantile(.98),
                             minimo=x.min(), maximo=x.max(), zeros_pct=100*x.eq(0).mean()))
    desc = pd.DataFrame(rows)
    desc.to_csv(out / "Saude_estatistica_descritiva.csv", index=False, float_format="%.6g")
    return samples


def explore(linked, samples, out):
    monthly = linked.resample("MS")
    data = monthly[["nao_externas", "cardiorrespiratorias"]].sum()
    data["dias_calendario"] = monthly.size()
    minimum = np.ceil(data.dias_calendario * 2 / 3)
    for pol in POLS:
        data[f"dias_exposicao_{pol}"] = monthly[f"{pol}_ref"].count()
        data[f"media_{pol}"] = monthly[f"{pol}_ref"].mean().where(data[f"dias_exposicao_{pol}"].ge(minimum))
        data[f"dias_regressao_{pol}"] = samples[f"Amostra {POLS[pol]}"].resample("MS").size().reindex(data.index, fill_value=0)
    data.index.name = "mes"
    data.to_csv(out / "Saude_exploratoria_mensal.csv", float_format="%.6g", date_format="%Y-%m")

    fig, axes = plt.subplots(3, 1, figsize=(10.4, 7.3), sharex=True, layout="constrained")
    fig.suptitle("Congonhas | Cobertura, exposição e mortalidade de residentes", fontsize=16, fontweight="bold")
    width = 20
    axes[0].bar(data.index, data.nao_externas, width=width, color="#758aa4", label="Causas não externas")
    axes[0].plot(data.index, data.cardiorrespiratorias, lw=1.5, color="#a45130", label="Circulatórias e respiratórias")
    axes[0].set(ylabel="Óbitos no mês", ylim=(0, None))
    for pol, label in POLS.items():
        axes[1].plot(data.index, data[f"media_{pol}"], color=COLORS[pol], label=label, lw=1.6)
        axes[2].plot(data.index, 100*data[f"dias_regressao_{pol}"]/data.dias_calendario,
                     color=COLORS[pol], label=label, lw=1.45)
    axes[1].set(ylabel="Concentração (µg/m³)", ylim=(0, None))
    axes[2].set(ylabel="Dias no ajuste (%)", ylim=(0, 103), xlabel="Ano",
                xlim=(data.index[0]-pd.Timedelta(days=14), data.index[-1]+pd.offsets.MonthEnd(1)))
    axes[2].yaxis.set_major_formatter(PercentFormatter(100, decimals=0, symbol=""))
    for ax in axes:
        ax.axvspan(pd.Timestamp("2025-01-01"), data.index[-1]+pd.offsets.MonthEnd(1), color="#efe4cb", alpha=.60, lw=0, zorder=0)
        ax.legend(frameon=False, ncols=2, loc="upper left")
    axes[-1].xaxis.set_major_locator(mdates.YearLocator())
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    save_plot(fig, out, "Saude_exploracao_2018_2025")


# Cenários contrafactuais por meta, duração e poluente
def conama(path, out):
    data = pd.read_csv(path)
    assert len(data) == 20
    fig, axes = plt.subplots(2, 2, figsize=(9.7, 5.3), sharex=True, layout="constrained")
    fig.suptitle("Óbitos potencialmente evitáveis por etapa da Conama 506/2024", fontsize=15, fontweight="bold")
    for i, duration in enumerate(("anual", "24h")):
        row = data[data.duracao.eq(duration)]
        for j, (pol, label) in enumerate(POLS.items()):
            d = row[row.poluente.eq(pol)]
            ax = axes[i, j]
            spread = [d.evitaveis-d.inferior_rr, d.superior_rr-d.evitaveis]
            ax.errorbar(d.etapa, d.evitaveis, yerr=spread, fmt="o-", color=COLORS[pol], capsize=3)
            ax.set(title=f"{label} · {'Anual' if i == 0 else '24 h'}", ylim=(-.02*row.superior_rr.max(), 1.14*row.superior_rr.max()))
            if j == 0:
                ax.set_ylabel("Óbitos (estimativa)")
            if i == 1:
                ax.set_xlabel("Etapa")
    save_plot(fig, out, "Andreao_etapas_Conama")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--serie", type=Path, default=caminho(ROOT+"/serie_temporal_2018_2025/serie_diaria_APENAS_LOCAL.csv"))
    cli.add_argument("--rede", type=Path, default=caminho("output/10_avaliacao_rede/series_diarias_estacoes.csv"))
    cli.add_argument("--andreao", type=Path, default=caminho(ROOT+"/Cenarios_Andreao_Conama.csv"))
    cli.add_argument("--saida", type=Path, default=caminho(ROOT+"/serie_temporal_2018_2025"))
    args = cli.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": .27, "axes.axisbelow": True})
    linked = pd.read_csv(args.serie, parse_dates=["data"], index_col="data")
    observation = pd.read_csv(args.rede, parse_dates=["date"])
    coverage_and_episodes(observation, linked, args.saida)
    explore(linked, describe(linked, args.saida), args.saida)
    conama(args.andreao, args.saida)


if __name__ == "__main__":
    main()
