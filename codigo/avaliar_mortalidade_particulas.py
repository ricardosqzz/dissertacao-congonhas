"""Associação exploratória entre poluição observada e mortalidade diária em Congonhas."""
# Entradas editáveis em --sim-dir, --exposicao, --meteorologia e --saida.
# SIM: arquivos nacionais SIM_AAAA.zip; codmunres, tipobito, dtobito e causabas.
# Monitoramento: CSV com date, station_id, pollutant, value e valid_day.
# Meteorologia: cache de monitoramento validado com datetime, station_id, T e UR.
# Saídas: contagens anuais, RR, diagnóstico, figura e auditoria; série ligada apenas com --serie-local.
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from patsy import dmatrices, dmatrix
from scipy.optimize import minimize
from scipy.stats import norm
import statsmodels
import statsmodels.api as sm

from caminhos_congonhas import caminho

NETWORK = ("basilica", "lobo-leite", "matriz")
CALIBRATION_END = 2021
POLLS = ("PM10", "PM25")
ENDPOINTS = ("nao_externas", "cardiorrespiratorias")
URL = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/SIM/csv/Mortalidade_Geral_{}_csv.zip"
LABELS = {
    "primario": "Referência (média de 0–1 dia)",
    "tempo_4": "Tempo · 4 graus de liberdade/ano",
    "tempo_8": "Tempo · 8 graus de liberdade/ano",
    "lag_0": "Exposição no próprio dia",
    "lag_0_3": "Média de 0–3 dias",
    "rede_completa": "Somente dias com as três estações",
    "rede_fixa": "Lobo Leite e Matriz nos mesmos dias",
    "lobo_leite": "Exposição em Lobo Leite",
    "met_lobo_leite": "Meteorologia de Lobo Leite",
    "fora_2020_2022": "Exclusão de 2020–2022",
    "sem_2025": "Exclusão de 2025 (SIM preliminar)",
    "estratos": "Poisson condicional · mês e dia da semana",
}


# SIM por residência e data de ocorrência
def read_sim(folder, years, calendar):
    daily = []
    provenance = []
    for year in years:
        path = folder / f"SIM_{year}.zip"
        with zipfile.ZipFile(path) as z:
            members = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(members) != 1:
                raise ValueError(f"{path}: esperado um único CSV")
            with z.open(members[0]) as f:
                columns = ("codmunres", "tipobito", "dtobito", "causabas")
                chunks = pd.read_csv(f, sep=";", encoding="latin1", dtype=str,
                                     usecols=lambda s: s.lower() in columns, chunksize=200_000)
                kept = []
                for block in chunks:
                    block.columns = block.columns.str.lower()
                    active = (block.codmunres.str.strip().isin(["311800", "3118007"])
                              & block.tipobito.str.strip().eq("2"))
                    kept.append(block.loc[active])
                rows = pd.concat(kept, ignore_index=True)
        if rows.empty:
            raise ValueError(f"Nenhum óbito de residentes identificado em {path}")
        dates = pd.to_datetime(rows.dtobito.str.strip().str.zfill(8), format="%d%m%Y", errors="coerce")
        date_ok = dates.dt.year.eq(year)
        causes = rows.causabas.str.strip().str.upper()
        # Causas naturais incluem U07 (CID-10); lesões e códigos externos não entram.
        natural = causes.str.fullmatch(r"[A-RU][0-9]{2}[0-9A-Z]?", na=False)
        heart_lung = natural & causes.str.startswith(("I", "J"), na=False)
        selected = pd.DataFrame({
            "data": dates[date_ok], "nao_fetais": 1,
            "nao_externas": natural[date_ok].astype(int),
            "cardiorrespiratorias": heart_lung[date_ok].astype(int),
        })
        daily.append(selected.groupby("data").sum())
        with path.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        provenance.append(dict(ano=year, url=URL.format(year), sha256=digest,
                               obitos_nao_fetais=len(rows),
                               datas_ausentes=int(dates.isna().sum()),
                               datas_de_outro_ano=int((dates.notna() & ~date_ok).sum()),
                               causas_ausentes=int(causes.isna().sum() + causes.eq("").sum())))
        print("SIM conferido", year, len(rows), flush=True)
    return pd.concat(daily).reindex(calendar, fill_value=0), provenance


# Exposição diária e meteorologia local
def lag(series, length):
    return series.rolling(length, min_periods=length).mean()


def exposures(path, calendar):
    raw = pd.read_csv(path, parse_dates=["date"])
    raw = raw[raw.valid_day & raw.station_id.isin(NETWORK) & raw.pollutant.isin(POLLS)]
    result = pd.DataFrame(index=calendar)
    for pol in POLLS:
        panel = raw[raw.pollutant.eq(pol)].pivot(index="date", columns="station_id", values="value")
        panel = panel.reindex(index=calendar, columns=NETWORK)
        count = panel.notna().sum(axis=1)
        overlap = panel[count.eq(len(NETWORK)) & (panel.index.year <= CALIBRATION_END)]
        if len(overlap) < 30:
            raise ValueError(f"Amostra comum insuficiente para harmonizar as estações: {pol}")
        bias = overlap.mean() - overlap.mean().mean()
        composite = panel.sub(bias, axis="columns").mean(axis=1).where(count.ge(2))
        result[f"{pol}_n"] = count
        result[f"{pol}_ref"] = composite
        result[f"{pol}_lag01"] = lag(composite, 2)
        result[f"{pol}_lag03"] = lag(composite, 4)
        result[f"{pol}_completa"] = lag(panel.mean(axis=1).where(count.eq(len(NETWORK))),2)
        result[f"{pol}_fixa"] = lag(panel[["lobo-leite", "matriz"]].mean(axis=1, skipna=False), 2)
        result[f"{pol}_lobo"] = lag(panel["lobo-leite"],2)
    return result


def meteorology(path, calendar):
    met = pd.read_pickle(path)
    data = pd.DataFrame(index=calendar)
    for station, suffix in [("casa-de-pedra", ""), ("lobo-leite", "_ll")]:
        subset = met.loc[met.station_id.eq(station), ["datetime", "T", "UR"]].set_index("datetime").sort_index()
        subset["T"] = subset["T"].where(subset["T"].between(-10, 50))
        subset["UR"] = subset["UR"].where(subset["UR"].between(0, 100))
        hourly = subset.groupby(level=0).mean()
        daily = hourly.resample("D")
        valid = daily.mean().where(daily.count().ge(18)).reindex(calendar)
        data["temperatura"+suffix] = lag(valid["T"],4)
        data["umidade"+suffix] = lag(valid["UR"],4)
    return data


# GLM com splines e covariância robusta ao calendário
def calendar_lag_covariance(x, mu, residuals, dates, bandwidth=7):
    bread = np.linalg.inv((x.T * mu) @ x)
    score = pd.DataFrame(x * residuals[:, None], index=dates)
    score = score.reindex(pd.date_range(dates.min(), dates.max())).fillna(0).to_numpy()
    meat = score.T @ score
    for length in range(1, bandwidth+1):
        term = score[length:].T @ score[:-length]
        meat += (1-length/(bandwidth+1)) * (term + term.T)
    n, k = x.shape
    return (n/(n-k)) * bread @ meat @ bread


def correlation_at_lag(residual, index, days):
    series = pd.Series(residual, index=index)
    return float(series.corr(series.rename(index=lambda day: day + pd.Timedelta(days=days))))


def fit_daily_glm(frame, response, yearly_df):
    df = yearly_df*frame.index.year.nunique()
    formula = f"{response} ~ expo + cr(tempo, df={df}, constraints='center') + C(dia_semana)"
    formula += " + cr(temp, df=4, constraints='center') + cr(ur, df=3, constraints='center')"
    y, x = dmatrices(formula, frame, return_type="dataframe", NA_action="raise")
    model = sm.GLM(y, x, family=sm.families.Poisson()).fit(maxiter=100, tol=1e-9)
    if not model.converged:
        raise RuntimeError("GLM sem convergência")
    return model, y.iloc[:,0], x, df


def quasi(frame, response, yearly_df):
    d = frame
    model, y, x, df = fit_daily_glm(d,response,yearly_df)
    ix = x.columns.get_loc("expo")
    mu = np.asarray(model.fittedvalues)
    raw = y.to_numpy() - mu
    phi = float(model.pearson_chi2/model.df_resid)
    se_quasi = float(model.bse["expo"]*np.sqrt(max(1,phi)))
    se_hac = float(np.sqrt(calendar_lag_covariance(x.to_numpy(), mu, raw, d.index)[ix,ix]))
    pearson = raw/np.sqrt(mu)
    return dict(beta=float(model.params["expo"]), erro_padrao=se_quasi,
                ep_hac_7d=se_hac, phi_pearson=phi, zeros_observados_pct=float(100*y.eq(0).mean()),
                zeros_poisson_pct=float(100*np.exp(-mu).mean()),
                acf_1d=correlation_at_lag(pearson,d.index,1),
                acf_7d=correlation_at_lag(pearson,d.index,7), g_l_tempo=df,
                dias=len(d), obitos=int(y.sum()))


# Poisson condicional estratificado no tempo
def conditional(frame, response):
    d = frame.copy()
    day_key = d.index.to_period("M").astype(str)+"/"+d.dia_semana.astype(str).to_numpy()
    d["estrato"] = day_key
    kept = d.groupby("estrato")[response].transform("size").ge(2)
    d = d.loc[kept & d.groupby("estrato")[response].transform("sum").gt(0)].copy()
    group = pd.factorize(d.estrato, sort=True)[0]
    x = np.asarray(dmatrix("expo + cr(temp, df=4, constraints='center') + cr(ur, df=3, constraints='center')",
                          d, return_type="dataframe").drop(columns="Intercept"))
    y = d[response].to_numpy()
    totals = np.bincount(group, weights=y)

    def evaluate(beta):
        eta = x @ beta
        top = np.full(totals.size,-np.inf)
        np.maximum.at(top,group,eta)
        e = np.exp(eta-top[group])
        normalizer = np.bincount(group,weights=e)
        mean = (totals/normalizer)[group]*e
        loss = totals @ (np.log(normalizer)+top) - y @ eta
        return loss, x.T@(mean-y), mean

    result = minimize(lambda b:evaluate(b)[:2], np.zeros(x.shape[1]), method="BFGS", jac=True,
                      options={"gtol":1e-7, "maxiter":150})
    if not result.success and np.linalg.norm(result.jac,np.inf)>1e-5:
        raise RuntimeError(f"Poisson condicional: {result.message}")
    mean = evaluate(result.x)[2]
    avg = np.zeros((len(totals), x.shape[1]))
    np.add.at(avg,group,mean[:,None]*x)
    centered = x-avg[group]/totals[group,None]
    fisher = (centered.T*mean)@centered
    phi = float((((y-mean)**2)/mean).sum()/(len(d)-len(totals)-x.shape[1]))
    se = np.sqrt(np.linalg.inv(fisher)[0,0]*max(1,phi))
    return dict(beta=float(result.x[0]),erro_padrao=float(se),phi_pearson=phi,
                dias=len(d),obitos=int(y.sum()),estratos=len(totals))


def summary(values):
    beta, se = values["beta"], values["erro_padrao"]
    bound = norm.ppf(.975)
    values.update(rr=float(np.exp(beta)),ic95_inf=float(np.exp(beta-bound*se)),
                  ic95_sup=float(np.exp(beta+bound*se)))
    if "ep_hac_7d" in values:
        robust = values["ep_hac_7d"]
        values.update(ic95_hac_inf=float(np.exp(beta-bound*robust)),
                      ic95_hac_sup=float(np.exp(beta+bound*robust)))
    return values


def run_models(frame):
    models=[]
    versions=[
        ("primario","lag01",6,""), ("tempo_4","lag01",4,""), ("tempo_8","lag01",8,""),
        ("lag_0","ref",6,""), ("lag_0_3","lag03",6,""),
        ("lag01_em_dias_lag03","lag01",6,""), ("rede_completa","completa",6,""),
        ("rede_fixa","fixa",6,""), ("lobo_leite","lobo",6,""), ("met_lobo_leite","lag01",6,"_ll"),
        ("fora_2020_2022","lag01",6,""), ("sem_2025","lag01",6,""), ("estratos","lag01",6,"")
    ]
    for pol in POLLS:
        for endpoint in ENDPOINTS:
            diagnostics = versions if endpoint==ENDPOINTS[0] else versions[:1]
            for version, column, df, met in diagnostics:
                s = frame.assign(expo=frame[f"{pol}_{column}"]/10,
                                 temp=frame["temperatura"+met],ur=frame["umidade"+met])
                s = s.dropna(subset=["expo","temp","ur"])
                if version=="lag01_em_dias_lag03":
                    s = s[s[f"{pol}_lag03"].notna()]
                if version=="fora_2020_2022":
                    s = s[~s.index.year.isin([2020,2021,2022])]
                if version=="sem_2025":
                    s = s[s.index.year != 2025]
                fit = conditional(s,endpoint) if version=="estratos" else quasi(s,endpoint,df)
                models.append(dict(poluente=pol,desfecho=endpoint,modelo=version,**summary(fit)))
                print(pol,endpoint,version,round(fit["rr"],5),flush=True)
    return pd.DataFrame(models)


# Figura de referência e sensibilidades
def figure(results, target):
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,
                         "axes.labelcolor":"#273e39","text.color":"#273e39"})
    fig, axes = plt.subplots(1,2,figsize=(12,6.2),sharey=True,sharex=True)
    fig.subplots_adjust(left=.32,right=.97,bottom=.18,top=.85,wspace=.16)
    for ax, pol, label in zip(axes,POLLS,("MP₁₀","MP₂,₅"),strict=True):
        subset=results[(results.poluente==pol) & (results.desfecho==ENDPOINTS[0])].set_index("modelo")
        ax.axvline(1,color="#687e75",linestyle="--",linewidth=1)
        for row,(key,title) in enumerate(LABELS.items()):
            v=subset.loc[key]
            ink="#9a3347" if key=="primario" else "#35736a"
            ax.errorbar(v.rr,row,xerr=[[v.rr-v.ic95_inf],[v.ic95_sup-v.rr]],fmt="o",
                        ms=6 if key=="primario" else 4,color=ink,capsize=2)
        ax.set_yticks(range(len(LABELS)),list(LABELS.values()))
        ax.set_ylim(len(LABELS)-.5,-.5)
        ax.grid(axis="x",color="#d7e2df")
        ax.set_title(label,fontweight="bold")
    fig.suptitle("Partículas e mortalidade diária de residentes de Congonhas",
                 fontsize=16,fontweight="bold",y=.96)
    fig.supxlabel("Razão de risco por incremento de 10 µg/m³ e IC 95%",y=.08,fontsize=11)
    fig.savefig(target/"RR_mortalidade_particulas.png",dpi=210,facecolor="white")
    fig.savefig(target/"RR_mortalidade_particulas.svg",facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sim-dir",type=Path,default=caminho("saude/datasus_sim"))
    parser.add_argument("--exposicao",type=Path,default=caminho("output/10_avaliacao_rede/series_diarias_estacoes.csv"))
    parser.add_argument("--meteorologia",type=Path,default=caminho("cache/monitoramento_mma/horas.pkl.gz"))
    parser.add_argument("--saida",type=Path,default=caminho("output/16_revisao_pos_banca/avaliacao_sanitaria/serie_temporal_2018_2025"))
    parser.add_argument("--inicio",type=int,default=2018)
    parser.add_argument("--fim",type=int,default=2025)
    parser.add_argument("--serie-local",action="store_true",help="Grava a série de datas apenas no projeto local")
    args=parser.parse_args()
    calendar=pd.date_range(f"{args.inicio}-01-01",f"{args.fim}-12-31",name="data")
    mortality,audit=read_sim(args.sim_dir,range(args.inicio,args.fim+1),calendar)
    spinup=pd.date_range(calendar[0]-pd.Timedelta(days=3),calendar[-1],name="data")
    frame=mortality.join(exposures(args.exposicao,spinup)).join(meteorology(args.meteorologia,spinup))
    frame=frame.assign(tempo=(frame.index-calendar[0]).days,dia_semana=frame.index.dayofweek)
    results=run_models(frame)
    args.saida.mkdir(parents=True,exist_ok=True)
    results.to_csv(args.saida/"regressao_mortalidade.csv",index=False,float_format="%.8g")
    annual=mortality.groupby(calendar.year).sum()
    annual.index.name="ano"
    for pol in POLLS:
        okay=frame[[f"{pol}_lag01","temperatura","umidade"]].notna().all(axis=1)
        annual[f"dias_analise_{pol}"]=okay.groupby(calendar.year).sum()
    annual.to_csv(args.saida/"mortalidade_serie_resumo_anual.csv")
    if args.serie_local:
        frame.to_csv(args.saida/"serie_diaria_APENAS_LOCAL.csv")
    figure(results,args.saida)
    metadata={"periodo":[str(calendar[0].date()),str(calendar[-1].date())],"dias_calendario":len(calendar),"SIM":audit,
              "estacoes_exposicao":NETWORK,"calibracao_rede_ate":CALIBRATION_END,
              "estacao_meteorologica":"Casa de Pedra","statsmodels":statsmodels.__version__,
              "controle":"6 graus de liberdade por ano, dia da semana, temperatura e umidade em lag 0–3",
              "rr_incremento_ug_m3":10,"desfecho_principal":ENDPOINTS[0],"software": "Python/statsmodels; patsy; scipy"}
    for field, path in [("exposicao",args.exposicao),("meteorologia",args.meteorologia)]:
        with path.open("rb") as stream:
            metadata[field] = {"arquivo": path.name, "sha256": hashlib.file_digest(stream,"sha256").hexdigest()}
    (args.saida/"auditoria_serie_temporal.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf8")


if __name__ == "__main__":
    main()
