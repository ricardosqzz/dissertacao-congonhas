"""Diagnósticos gráficos e validação temporal da análise sanitária de Congonhas."""
# Entrada em --serie: série diária local, com data, contagens, PM10_lag01, PM25_lag01,
# temperatura, umidade, tempo e dia_semana. Gerar com avaliar_mortalidade_particulas.py --serie-local.
# Saída em --saida: gráficos e tabelas agregadas. Nenhuma data individual de óbito é exportada.
import argparse
import hashlib
import json
from pathlib import Path

from avaliar_mortalidade_particulas import POLLS, fit_daily_glm, quasi, summary
from caminhos_congonhas import caminho
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.special import xlogy
from scipy.stats import norm, poisson
import statsmodels.api as sm
import statsmodels.formula.api as smf

OUT = "output/16_revisao_pos_banca/avaliacao_sanitaria/serie_temporal_2018_2025"
COLORS = {"PM10":"#19736b","PM25":"#9b4763"}
LABELS = {"PM10":"MP₁₀","PM25":"MP₂,₅"}
RESPONSE = "nao_externas"
N_SIM = 199
SEED = 31041
LAGS = np.arange(1,31)

# Amostra e resíduos dos modelos publicados
def inputs(frame, poll):
    return frame.assign(expo=frame[f"{poll}_lag01"]/10, temp=frame.temperatura,
                        ur=frame.umidade).dropna(subset=["expo","temp","ur"])


def quantile_residual(y, mu, rng):
    u = poisson.cdf(y-1,mu)+rng.random(len(mu))*poisson.pmf(y,mu)
    eps = np.finfo(float).eps
    return norm.ppf(np.clip(u,eps,1-eps))


def calendar_pairs(index):
    offsets = (index-index.min()).days.to_numpy()
    days = np.full(offsets.max()+1,-1,dtype=int)
    days[offsets] = np.arange(len(offsets))
    pairs=[]
    for k in LAGS:
        left, right = days[:-k],days[k:]
        keep = (left>=0)&(right>=0)
        pairs.append((left[keep],right[keep]))
    return pairs


def acf(residual, pairs):
    return np.array([np.corrcoef(residual[a],residual[b])[0,1] for a,b in pairs])


# Simulação com reestimação no calendário observado
def diagnose(data, rng):
    fit, y, design, _ = fit_daily_glm(data,RESPONSE,6)
    x = design.to_numpy()
    y = y.to_numpy(dtype=int)
    mu = np.asarray(fit.fittedvalues)
    pearson = (y-mu)/np.sqrt(mu)
    order = norm.ppf((np.arange(len(mu))+.5)/len(mu))
    q = np.sort(quantile_residual(y,mu,rng))
    pairs = calendar_pairs(data.index)
    corr = acf(pearson,pairs)
    simulated_q, simulated_acf = [],[]
    for _ in range(N_SIM):
        y_sim = rng.poisson(mu)
        trial = sm.GLM(y_sim,x,family=sm.families.Poisson()).fit(start_params=np.asarray(fit.params),maxiter=80)
        if not trial.converged:
            raise RuntimeError("Modelo simulado sem convergência")
        mean = trial.fittedvalues
        simulated_q.append(np.sort(quantile_residual(y_sim,mean,rng)))
        simulated_acf.append(acf((y_sim-mean)/np.sqrt(mean),pairs))
    qs=np.asarray(simulated_q)
    corrs=np.asarray(simulated_acf)
    q_lo,q_hi=np.quantile(qs,[.025,.975],axis=0)
    acf_lo,acf_hi=np.quantile(corrs,[.025,.975],axis=0)
    q_error=np.sqrt(np.mean((q-order)**2))
    q_error_sim=np.sqrt(np.mean((qs-order)**2,axis=1))
    cooks = np.asarray(fit.get_influence().cooks_distance[0])
    k = max(1,int(np.ceil(len(y)*.01)))
    core=np.ones(len(y),dtype=bool)
    core[np.argsort(cooks)[-k:]]=False
    trimmed=summary(quasi(data.iloc[core],RESPONSE,6))
    baseline=summary(quasi(data,RESPONSE,6))
    diagnostics=dict(dias=len(y),obitos=int(y.sum()),qq_rmse=float(q_error),
                     qq_frac_fora=float(((q<q_lo)|(q>q_hi)).mean()),
                     qq_p_sim=float((1+np.sum(q_error_sim>=q_error))/(N_SIM+1)),
                     acf_p_max_sim=float((1+np.sum(np.abs(corrs).max(axis=1)>=np.abs(corr).max()))/(N_SIM+1)),
                     acf_max_abs=float(np.abs(corr).max()),lag_maior_acf=int(LAGS[np.abs(corr).argmax()]),
                     rr=baseline["rr"],rr_sem_top1pct=trimmed["rr"],ic95_inf_sem_top1pct=trimmed["ic95_inf"],
                     ic95_sup_sem_top1pct=trimmed["ic95_sup"],n_dias_influentes=k)
    return dict(data=data,y=y,mu=mu,pearson=pearson,order=order,q=q,q_lo=q_lo,q_hi=q_hi,
                acf=corr,acf_lo=acf_lo,acf_hi=acf_hi,stats=diagnostics)


# Validação temporal da informação incremental do MP
def forecast_checks(data, poll):
    # Tendência linear e harmônicos permitem extrapolar sem refazer curvas no teste.
    x=data.assign(anos=data.tempo/365.25)
    for j in (1,2):
        x[f"seno{j}"]=np.sin(2*np.pi*j*x.anos)
        x[f"cosseno{j}"]=np.cos(2*np.pi*j*x.anos)
    base=f"{RESPONSE} ~ anos+seno1+cosseno1+seno2+cosseno2+C(dia_semana)"
    base+=" + cr(temp,df=4,constraints='center') + cr(ur,df=3,constraints='center')"
    rows=[]
    for year in sorted(set(x.index.year) & set(range(2022, int(x.index.year.max())+1))):
        train=x[x.index.year<year]
        test=x[x.index.year==year]
        obs=test[RESPONSE].to_numpy()
        scores=[]
        for formula in (base,base+"+expo"):
            fit=smf.glm(formula,data=train,family=sm.families.Poisson()).fit()
            if not fit.converged:
                raise RuntimeError(f"Validação sem convergência: {poll}/{year}")
            fitted=np.asarray(fit.predict(test))
            dev=2*np.mean(xlogy(obs,obs/fitted)-(obs-fitted))
            scores.append((dev,np.abs(obs-fitted).mean()))
        (without,mae0),(with_mp,mae1)=scores
        rows.append(dict(poluente=poll,ano_teste=year,dias_treino=len(train),dias_teste=len(test),
                         dev_sem_MP=without,dev_com_MP=with_mp,delta_dev_pct=100*(with_mp/without-1),
                         erro_absoluto_sem_MP=mae0,erro_absoluto_com_MP=mae1))
    return rows


# Figuras agregadas para o visualizador
def sheet(title, subtitle, n=2, height=7.6):
    fig, axes = plt.subplots(n,2,figsize=(11.6,height),layout="constrained",squeeze=False)
    fig.suptitle(title+"\n"+subtitle,fontsize=14,fontweight="bold",color="#18332f")
    return fig, axes


def save(fig, output, stem):
    fig.savefig(output/(stem+".webp"),dpi=140,facecolor="#ffffff",pil_kwargs={"quality":91,"method":5})
    fig.savefig(output/(stem+".pdf"),facecolor="#ffffff")
    plt.close(fig)


def assumptions(results, out, period):
    fig, axes=sheet("Resíduos e dependência no tempo",f"Óbitos por causas não externas · modelos de referência de {period}",n=3,height=10.9)
    for i,(p,d) in enumerate(results.items()):
        c=COLORS[p]
        ax=axes[0,i]
        ax.fill_between(d["order"],d["q_lo"],d["q_hi"],color=c,alpha=.16,label="Faixa pontual simulada de 95%")
        ax.plot(d["order"],d["q"],color=c,lw=1.7,label="Resíduos observados")
        ax.plot([-3.6,3.6],[-3.6,3.6],"--",color="#64716e",lw=1,label="Referência normal")
        ax.set(title=f"{LABELS[p]} · Q–Q dos resíduos quantílicos",xlabel="Quantil normal teórico",ylabel="Quantil observado")
        if i==0: ax.legend(frameon=False,fontsize=8)
        ax=axes[1,i]
        ax.fill_between(LAGS,d["acf_lo"],d["acf_hi"],color=c,alpha=.16)
        ax.axhline(0,color="#64716e",lw=.8)
        ax.vlines(LAGS,0,d["acf"],color=c,lw=1.4)
        ax.scatter(LAGS,d["acf"],color=c,s=11)
        ax.set(title=f"{LABELS[p]} · Autocorrelação dos resíduos",xlabel="Defasagem no calendário (dias)",ylabel="Correlação de Pearson")
        ax=axes[2,i]
        res=pd.DataFrame({"mu":d["mu"],"resíduo":d["pearson"]})
        levels=pd.qcut(res.mu,10,duplicates="drop")
        b=res.groupby(levels,observed=True)
        x=b.mu.mean()
        center=b["resíduo"].mean()
        q= b["resíduo"].quantile([.10,.9]).unstack()
        ax.fill_between(x,q[.1],q[.9],alpha=.14,color=c,label="P10 a P90")
        ax.plot(x,center,"o-",color=c,ms=4,label="Média na faixa")
        ax.axhline(0,color="#64716e",lw=.8,ls="--")
        ax.set(title=f"{LABELS[p]} · Resíduos por faixa ajustada",xlabel="Óbitos diários esperados (média na faixa)",ylabel="Resíduo de Pearson")
        if i==0: ax.legend(frameon=False,fontsize=8)
    save(fig,out,"Diagnostico_residuos")


def history(results, out):
    fig, axes=sheet("Série histórica do recorte sanitário","Médias mensais calculadas nos dias com exposição e meteorologia completas",height=7.6)
    for i,(p,d) in enumerate(results.items()):
        c=COLORS[p]
        f=d["data"].assign(esperados=d["mu"],observados=d["y"],mp=d["data"].expo*10)
        monthly=f.resample("MS")
        obs=monthly[["esperados","observados","mp"]].mean()
        low=monthly.mp.quantile(.25)
        high=monthly.mp.quantile(.75)
        ax=axes[0,i]
        ax.plot(obs.index,obs.observados,color=c,lw=1.5,label="Observados")
        ax.plot(obs.index,obs.esperados,color="#253b39",lw=1.5,ls="--",label="Ajustados")
        sparse=monthly.size().between(1,14)
        ax.scatter(obs.index[sparse],obs.observados[sparse],color=c,s=14,marker="x",label="Menos de 15 dias")
        ax.set(title=f"{LABELS[p]} · Mortalidade",ylabel="Óbitos por dia")
        ax.legend(frameon=False,fontsize=8,ncol=2,loc="upper right")
        ax=axes[1,i]
        ax.fill_between(obs.index,low,high,color=c,alpha=.16,label="P25 a P75 diários")
        ax.plot(obs.index,obs.mp,color=c,lw=1.7,label="Média mensal")
        ax.set(title=f"{LABELS[p]} · Concentração de 0–1 dia",ylabel="Concentração (µg/m³)")
        ax.legend(frameon=False,fontsize=8)
        for axis in axes[:,i]:
            axis.xaxis.set_major_locator(mdates.YearLocator())
            axis.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    save(fig,out,"Diagnostico_serie_historica")


def distributions(results,out):
    fig, axes=sheet("Distribuições observadas e ajustadas","Dias incluídos nos modelos de referência · faixa superior agrupada a partir de cinco óbitos",n=3,height=10.2)
    for i,(p,d) in enumerate(results.items()):
        c=COLORS[p]
        ax=axes[0,i]
        k=np.arange(6)
        obs=np.bincount(np.minimum(d["y"],5),minlength=6)/len(d["y"])
        expected=np.r_[[poisson.pmf(j,d["mu"]).mean() for j in range(5)],poisson.sf(4,d["mu"]).mean()]
        ax.bar(k-.18,100*obs,width=.35,color=c,label="Observado")
        ax.bar(k+.18,100*expected,width=.35,color="#b3c4c0",label="Poisson ajustado")
        ax.set(xticks=k,xticklabels=["0","1","2","3","4","5+"],title=f"{LABELS[p]} · Distribuição diária de óbitos",xlabel="Óbitos",ylabel="Dias (%)")
        if i==0: ax.legend(frameon=False,fontsize=8)
        ax=axes[1,i]
        concentration=10*d["data"].expo
        ax.hist(concentration,bins="fd",color=c,alpha=.84)
        ax.axvline(concentration.median(),ls="--",color="#263d39",label="Mediana")
        ax.set(title=f"{LABELS[p]} · Histograma da exposição",xlabel="Concentração de 0–1 dia (µg/m³)",ylabel="Dias")
        if i==0: ax.legend(frameon=False,fontsize=8)
        ax=axes[2,i]
        by_year=concentration.groupby(concentration.index.year)
        ax.boxplot([s.to_numpy() for _,s in by_year],tick_labels=[str(y) for y,_ in by_year],patch_artist=True,
                   boxprops={"facecolor":c,"alpha":.52},medianprops={"color":"#243833","linewidth":1.6},
                   flierprops={"marker":".","markersize":3,"markeredgecolor":c,"alpha":.65})
        ax.set(title=f"{LABELS[p]} · Boxplot da exposição por ano",ylabel="Concentração de 0–1 dia (µg/m³)",xlabel="Ano")
    save(fig,out,"Diagnostico_distribuicoes")


def validation_chart(rows,out):
    fig, ax=plt.subplots(figsize=(9,4.2),layout="constrained")
    for i,p in enumerate(POLLS):
        d=rows[rows.poluente.eq(p)]
        ax.bar(d.ano_teste+(-.18 if i==0 else .18),d.delta_dev_pct,width=.33,color=COLORS[p],label=LABELS[p],zorder=3)
    ax.axhline(0,color="#4e5d57",lw=1)
    ax.set(title="O material particulado melhora a previsão dentro de cada ano reservado?",
           xlabel="Ano reservado para teste",ylabel="Mudança no desvio médio de Poisson (%)",xticks=sorted(rows.ano_teste.unique()))
    ax.legend(frameon=False,ncol=2)
    ax.grid(axis="y",color="#e1e9e6",zorder=0)
    save(fig,out,"Diagnostico_validacao_temporal")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--serie",type=Path,default=caminho(OUT+"/serie_diaria_APENAS_LOCAL.csv"))
    cli.add_argument("--saida",type=Path,default=caminho(OUT+"/diagnosticos"))
    args=cli.parse_args()
    frame=pd.read_csv(args.serie,index_col="data",parse_dates=["data"])
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("O calendário de entrada deve ser único e ordenado.")
    rng=np.random.default_rng(SEED)
    results, validation={},[]
    for poll in POLLS:
        data=inputs(frame,poll)
        results[poll]=diagnose(data,rng)
        validation.extend(forecast_checks(data,poll))
        print("Diagnóstico concluído",poll,flush=True)
    out=args.saida
    out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,
                         "axes.labelcolor":"#253633","axes.titlesize":11,
                         "axes.grid":True,"grid.alpha":.24,"axes.axisbelow":True})
    assumptions(results,out,f"{frame.index.year.min()} a {frame.index.year.max()}")
    history(results,out)
    distributions(results,out)
    val=pd.DataFrame(validation)
    validation_chart(val,out)
    val.to_csv(out/"validacao_temporal.csv",index=False,float_format="%.7g")
    pd.DataFrame([dict(poluente=p,**d["stats"]) for p,d in results.items()]).to_csv(out/"resumo_diagnosticos.csv",index=False,float_format="%.7g")
    with args.serie.open("rb") as f:
        metadata=dict(simulacoes=N_SIM,semente=SEED,serie_sha256=hashlib.file_digest(f,"sha256").hexdigest())
    (out/"auditoria_diagnosticos.json").write_text(json.dumps(metadata,indent=2),"utf8")


if __name__=="__main__":
    main()
