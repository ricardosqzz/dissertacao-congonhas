"""Comparação bruta e padronizada das frequências condicionais de concentrações elevadas."""
# Entrada em --entrada, Setores.csv (poluente, duracao, vento, freq, freq_pad, freq_prior).
# Saída em --saida. Dois painéis do P95 horário com a mesma escala.
from pathlib import Path
import argparse
import pandas as pd
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

def figure(table,path):
    dat=pd.read_csv(table)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'path','svg.hashsalt':'vento-congonhas'})
    fig,axes=plt.subplots(1,2,figsize=(8.5,4.58))
    fig.subplots_adjust(left=.13,right=.972,top=.855,bottom=.245,wspace=.41)
    colors=['#68778b','#00726c','#b94816']
    for pol,label,ax in zip(['PM25','PM10'],['MP₂,₅','MP₁₀'],axes):
        x=dat.loc[(dat.poluente==pol)&(dat.duracao=='1h')].reset_index(drop=True)
        ax.set_title(label,pad=7,fontweight='bold',color='#173b50',fontsize=13)
        ax.axvline(5,color='#626c7b',ls=(0,(3,3)),lw=1,zorder=0)
        ax.set_xlim(0,14)
        ax.set_ylim(7.6,-.6)
        ax.set_xticks(range(0,15,2))
        ax.set_yticks(range(8),['Norte','Nordeste','Leste','Sudeste','Sul','Sudoeste','Oeste','Noroeste'])
        ax.set_axisbelow(True)
        ax.grid(axis='x',color='#d6dfe4',lw=.65)
        for y,r in x.iterrows():
            ax.plot([r.freq,r.freq_pad],[y,y],color='#a0b2bd',lw=2,zorder=1)
            ax.scatter(r.freq,y,s=47,marker='o',edgecolors=colors[0],facecolors='white',linewidths=1.4,zorder=2)
            ax.scatter(r.freq_pad,y,s=32,color=colors[1],zorder=3)
            ax.scatter(r.freq_prior,y,s=35,color=colors[2],marker='D',linewidths=.4,edgecolors='white',zorder=4)
        ax.tick_params(axis='both',length=0,pad=5)
        for spine in ax.spines.values():spine.set_visible(False)
    fig.text(.53,.126,'Horas acima do P95 local (%)',ha='center',color='#173b50',fontsize=11)
    handles=[Line2D([],[],ls='none',marker=m,mec=c,mfc='white' if i==0 else c,markersize=6.5,label=u)for i,(c,m,u)in enumerate(zip(colors,['o','o','D'],['Grade, bruta','Grade, padronizada','Prioridades, padronizada']))]
    handles.append(Line2D([],[],color='#626c7b',ls='--',lw=1,label='Referência de 5%'))
    fig.legend(handles=handles,frameon=False,ncol=4,loc='lower center',bbox_to_anchor=(.5,.006),fontsize=9.4,columnspacing=1.08,handletextpad=.36,handlelength=1.4)
    fig.savefig(path,facecolor='white',metadata={'Date':None})
    plt.close(fig)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--entrada',type=Path,required=True)
    ap.add_argument('--saida',type=Path,required=True)
    opt=ap.parse_args()
    figure(opt.entrada,opt.saida)
