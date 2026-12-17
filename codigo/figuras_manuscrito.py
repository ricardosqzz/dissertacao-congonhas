"""Figuras em inglês do manuscrito, no mesmo enquadramento da dissertação."""
# Entradas: caminhos_projeto.json, polígonos de zonas e células, receptor_id,
# quintile, lisa, papel, pares por estação e erro horário de 2023.
# Saídas: artigo/figuras, arquivos vetoriais do manuscrito e PDF para revisão.
import json
from xml.etree import ElementTree as ET
from pathlib import Path
import argparse
from unittest.mock import patch
import geopandas as gpd
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.text import Text

from caminhos_congonhas import caminho
import cartografia_apendices as cart
from figuras_cenario_geral import MANAGEMENT_PALETTE, LISA
from figuras_analises_direcionais import QUINT as QCOL
from svg_compativel_word import convert

ROOT = caminho("")
BASE = ROOT/"output/16_revisao_pos_banca"
POLS = ["PM10","PM25"]
PM = ["PM₁₀","PM₂.₅"]
TRAN = {"Baixo–baixo":"Low–low","Alto–alto":"High–high","Alto–baixo":"High–low","Baixo–alto":"Low–high",
        "Não significativo":"Not significant","Prioridade receptora":"Receptor priority","Controle de fontes":"Source control",
        "Menor impacto relativo":"Lower relative impact","Acompanhamento":"Follow-up","Informação insuficiente":"Insufficient data"}
SET = Text.set_text


def english(self, value):
    if isinstance(value,str):
        value = value.replace("Geográficas","Geographic").replace("Escala 1:440.000","Scale 1:440,000")
        if "°" in value or value=="2,5":
            value=value.replace("°O","°W").replace(",",".")
    return SET(self,value)


def maps():
    zones = gpd.read_file(BASE/"zoneamento_pos_banca.gpkg")
    muni = gpd.GeoDataFrame(geometry=[zones.geometry.union_all()],crs=zones.crs)
    cells = gpd.read_file(BASE/"celulas_analise.gpkg")[["receptor_id","geometry"]]
    extent = json.loads((ROOT/"output/11_integracao/apendices/resumo_figuras.json").read_text("utf8"))["bounds_degrees"]
    roles = pd.read_csv(BASE/"gestao_voronoi/classificacao_celulas.csv").query("periodo=='anual'")
    panels = []
    for pol in POLS:
        fields = pd.read_csv(BASE/f"cenario_geral/{pol}_anual_receptores.csv")[["receptor_id","quintile","lisa"]]
        panel = cells.merge(fields,on="receptor_id",validate="one_to_one").merge(
            roles[roles.poluente.eq(pol)][["receptor_id","papel"]],on="receptor_id",validate="one_to_one")
        assert len(panel)==1008
        panel["quintile"] = "Q"+panel.quintile.astype(str)
        panels.append(panel)
    for field,title,colors in [
        ("quintile","Annual mean concentration by receptor quintile",QCOL),
        ("lisa","Local spatial association of annual mean concentrations",LISA),
        ("papel","Management priorities after accounting for population density",MANAGEMENT_PALETTE)]:
        shown = set().union(*(set(df[field]) for df in panels))
        palette = {TRAN.get(k,k):v for k,v in colors.items() if k in shown}
        for df in panels:
            df[field] = df[field].replace(TRAN)
            assert set(df[field]).issubset(palette), (field,set(df[field]),palette)
        with patch.object(Text,"set_text",english):
            cart.render(zones,muni,[field]*2,"article_"+field,PM,"",extent,panel_layers=panels,zone_layer=zones,
                        palette=palette,legend_categories=list(palette),filename=field,figure_title=title,
                        viewer_style=True,export_formats=("svg","pdf"))


def charts():
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9.5,"text.color":"#17374a","axes.labelcolor":"#17374a",
                         "xtick.color":"#37505f","ytick.color":"#37505f","axes.spines.right":False,
                         "axes.spines.top":False,"axes.spines.left":False,"axes.edgecolor":"#a1b2ba","svg.fonttype":"path"})
    def save(fig,stem):
        for suffix in ("svg","pdf"):
            fig.savefig(cart.OUT/f"{stem}.{suffix}",bbox_inches="tight",pad_inches=.08,facecolor="white")
        plt.close(fig)
    # Desempenho da redistribuição horária
    errors = pd.read_csv(BASE/"ajuste_horario/comparacao_grade/Validacao_estacoes.csv")
    fig, axs = plt.subplots(1,2,figsize=(7.4,3.05))
    fig.subplots_adjust(wspace=.26,bottom=.30,top=.84)
    for j,(pol,ax) in enumerate(zip(POLS,axs)):
        d=errors[errors.pollutant.eq(pol)]
        ax.set_title(PM[j],weight="bold",fontsize=11,color="#17374a")
        for i,(scenario,label,col) in enumerate([("base","Baseline","#275776"),("ajuste","Redistributed","#dc793e")]):
            values = d[d.scenario.eq(scenario)].groupby("block").rmse.mean().reindex(["Noite","Dia","Todas"])
            bars = ax.bar(np.arange(3)+.19*(i*2-1),values,width=.35,color=col,label=label,zorder=3)
            ax.bar_label(bars,fmt="%.1f",fontsize=8,padding=4)
        ax.set_ylim(0,900 if not j else 360)
        ax.set_xticks([0,1,2],["Night","Day","All hours"])
        ax.grid(axis="y",color="#dfe8ec",lw=.6)
        ax.tick_params(length=0,pad=5)
    axs[0].set_ylabel("Mean station RMSE (µg/m³)",labelpad=9)
    fig.legend(*axs[0].get_legend_handles_labels(),loc="lower center",frameon=False,ncol=2)
    save(fig,"timing")
    # Parcelas da concentração recebida
    summary=json.loads((BASE/"auditoria_editorial/Sintese_territorial.json").read_text("utf8"))
    abc=pd.read_csv(BASE/"gestao_voronoi/ABC_voronoi.csv").query("periodo=='anual'")
    values=[]
    for pol in POLS:
        u=summary[pol]["shares_total_pct"]
        groups=abc[abc.poluente.eq(pol)].set_index("grupo").participacao_pct
        v=[u["URB-NUC"],u["URB-VIA"],u["URB-FER"],groups.GERDAU,groups.SCOF]
        values.append([*v,100-sum(v)])
    fig,ax=plt.subplots(figsize=(7.4,3.4))
    fig.subplots_adjust(bottom=.19,left=.22,right=.89,top=.97)
    y=np.arange(6)
    for j,col in enumerate(["#205c7a","#c96337"]):
        pos=y+.16*(2*j-1)
        ax.hlines(pos,0,values[j],color=col,lw=1.6,zorder=2)
        ax.scatter(values[j],pos,c=col,s=26,label=PM[j],zorder=3,clip_on=False)
        for v,yp in zip(values[j],pos):
            ax.text(v+1.1,yp,f"{v:.2f}" if v<.1 else f"{v:.1f}",va="center",fontsize=8,color=col)
    ax.set_yticks(y,["Urban nuclei","Urban roads","Railways","Gerdau","Scof","Other groups"])
    ax.invert_yaxis()
    ax.set_xlim(0,60)
    ax.grid(axis="x",lw=.6,color="#dfe8ec")
    ax.tick_params(length=0,pad=5)
    ax.set_xlabel("Share of population-weighted modelled concentration (%)",labelpad=7)
    ax.legend(loc="lower right",frameon=False)
    save(fig,"contributions")


if __name__ == "__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--saida",type=Path,required=True)
    args.add_argument("--destino",type=Path,required=True)
    opt=args.parse_args()
    cart.OUT=opt.saida
    cart.OUT.mkdir(parents=True,exist_ok=True)
    opt.destino.mkdir(parents=True,exist_ok=True)
    maps()
    charts()
    ET.register_namespace("","http://www.w3.org/2000/svg")
    ET.register_namespace("xlink","http://www.w3.org/1999/xlink")
    for stem in ("timing","quintile","lisa","papel","contributions"):
        src,dst = cart.OUT/(stem+".svg"),opt.destino/(stem+".svg")
        if not convert(src,dst):
            dst.write_bytes(src.read_bytes())
        dst.write_bytes(b"\n".join(line.rstrip() for line in dst.read_bytes().splitlines())+b"\n")
