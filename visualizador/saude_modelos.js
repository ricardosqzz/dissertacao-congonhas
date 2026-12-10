"use strict";

const familyNames = {
  GLM_Poisson:"GLM Poisson", GLM_BinomialNegativa:"GLM binomial negativa",
  GAM_Poisson:"GAM Poisson", GAM_BinomialNegativa:"GAM binomial negativa",
};
const familyColors = [
  "var(--prof-obs)", "var(--muted)", "var(--prof-adjusted)", "var(--prof-base)",
];
const modelState = {pollutant:"PM10",family:"GAM_Poisson",metric:"deviance"};

function modelPicker(label, key, items, pane) {
  const id="health-model-"+key;
  const field=make("label",label,{for:id});
  const select=make("select",undefined,{id});
  for(const [value, title] of Object.entries(items)) select.append(make("option",title,{value}));
  select.value=modelState[key];
  select.onchange=()=>{
    modelState[key]=select.value;
    pane.replaceChildren();
    renderHealthModels(pane);
    $(id)?.focus({preventScroll:true});
  };
  field.append(select);
  return field;
}

function modelChart({title, description, series, ticks, xMax, yMin=0, yMax, yTicks, precision=1}) {
  const width=696, height=248, x0=51, x1=676, y0=18, y1=212;
  const x=t=>x0+(x1-x0)*t/xMax;
  const y=v=>y1-(y1-y0)*(v-yMin)/(yMax-yMin);
  const plot=node("svg",{viewBox:"0 0 "+width+" "+height,role:"img","aria-label":title,class:"model-plot"});
  plot.append(node("title",{},title),node("desc",{},description));
  for(const value of yTicks) {
    plot.append(node("line",{x1:x0,x2:x1,y1:y(value),y2:y(value),stroke:"var(--line)"}),
      node("text",{x:x0-8,y:y(value)+4,"text-anchor":"end"},format(value,precision)));
  }
  for(const [value,caption] of ticks) {
    const anchor=value===0?"start":value===xMax?"end":"middle";
    plot.append(node("text",{x:x(value),y:y1+19,"text-anchor":anchor},caption));
  }
  const legend=make("figcaption",undefined,{class:"profile-legend model-legend"});
  for(const line of series) {
    const active=line.points.filter(point=>point.value!==null);
    if (!active.length) continue;
    legend.append(modelKey(line.label,line.color,line.dash));
    let started=false;
    const path=line.points.map(point=>{
      if (point.value===null) {started=false;return "";}
      const mark=(started?"L":"M")+x(point.x)+" "+y(point.value);
      started=true;
      return mark;
    }).join(" ");
    plot.append(node("path",{d:path,fill:"none",stroke:line.color,"stroke-width":2.25,
      "stroke-linejoin":"round","stroke-dasharray":line.dash||""}));
    for(const point of active) {
      const mark=node("circle",{cx:x(point.x),cy:y(point.value),r:line.hollow?5:line.markers?4:2.1,fill:line.hollow?"none":line.color,
        stroke:line.hollow?line.color:line.markers?"var(--surface)":line.color,"stroke-width":line.hollow?1.5:line.markers?1:0});
      mark.append(node("title",{},line.label+" · "+point.label+" · "+format(point.value,3)));
      plot.append(mark);
    }
  }
  const figure=make("figure",undefined,{class:"model-figure"});
  figure.append(plot,legend);
  return figure;
}

function modelKey(text,color,dash) {
  const label=make("span",text);
  label.style.setProperty("--swatch-color",color);
  if(dash) label.classList.add("model-dashed");
  return label;
}

function fittedMonthly(pane, data, phase) {
  const model=modelState.family;
  const field=phase==="ajuste"?"ajustado":"estimado";
  const candidate=data.monthly.filter(r=>r.phase===phase&&r.model===model);
  const reference=data.monthly.filter(r=>r.phase===phase&&r.model==="GLM_Poisson");
  const first=phase==="ajuste"?2018:2022;
  const last=2025;
  const length=12*(last-first+1);
  const key=month=>(Number(month.slice(0,4))-first)*12+Number(month.slice(-2))-1;
  const fitting=new Map(candidate.map(r=>[key(r.month),r]));
  const actual=new Map(reference.map(r=>[key(r.month),r]));
  const labels=new Intl.DateTimeFormat("pt-BR",{month:"short",year:"numeric",timeZone:"UTC"});
  const makeSeries=(select,values,stable=null)=>Array.from({length},(_,i)=>{
    const r=values.get(i);
    return {x:i,label:labels.format(new Date(Date.UTC(first+Math.floor(i/12),i%12,1))),
      value:r&&(stable===null||r.stable===stable)?r[select]:null};
  });
  const observed=makeSeries("observed",actual);
  const adjusted=makeSeries("fitted",fitting,true);
  const warnings=makeSeries("fitted",fitting,false);
  const max=Math.max(1,...[...observed,...adjusted,...warnings].map(p=>p.value??0));
  const roof=Math.ceil(max*2)/2;
  const points=Array.from({length:5},(_,i)=>i*roof/4);
  const axis=Array.from({length:last-first+1},(_,i)=>[i*12,String(first+i)]);
  if (phase==="validacao" && !adjusted.some(p=>p.value!==null)) {
    pane.append(make("p","A validação desta família teve problemas de convergência. A linha pontilhada mostra somente as estimativas que o algoritmo chegou a produzir.",{class:"model-note"}));
  }
  pane.append(modelChart({
    title:"Óbitos observados e "+field+"s por mês", description:"Média em óbitos por dia, com pelo menos 15 dias comparáveis por mês. As lacunas preservam a ausência de dados.",
    series:[
      {label:"Observado",color:"var(--prof-obs)",points:observed},
      {label:phase==="ajuste"?"Ajustado no período":"Estimado no ano reservado",color:"var(--prof-adjusted)",dash:"7 4",points:adjusted},
      {label:"Estimativa com convergência instável",color:"var(--prof-base)",dash:"2 5",points:warnings},
    ], ticks:axis,xMax:length-1,yMax:roof,yTicks:points,precision:2,
  }));
}

const scoreNames={deviance:"Desvio médio de Poisson",mae:"Erro absoluto médio"};
function modelValidation(pane, data) {
  const score=modelState.metric, names=Object.keys(familyNames);
  const years=[...new Set(data.validation.map(row=>row.year))].sort();
  const values=data.validation.filter(r=>r.stable).map(r=>r[score]);
  const lo=Math.floor(Math.min(...values)*20)/20, hi=Math.ceil(Math.max(...values)*20)/20;
  const compare=names.map((name,i)=>({
    label:familyNames[name],color:familyColors[i],dash:i===3?"2 5":"",markers:true,hollow:i===3,
    points:years.map((year,j)=>{
      const r=data.validation.find(d=>d.model===name&&d.year===year);
      return {x:j,label:String(year),value:r?.stable?r[score]:null};
    }),
  }));
  pane.append(make("h3",scoreNames[score]+" por ano de teste"),
    modelChart({title:scoreNames[score],description:"Ajustes estáveis em cada ano reservado. Valores menores indicam menor erro.",
      series:compare,ticks:years.map((year,i)=>[i,String(year)]),xMax:years.length-1,yMin:lo-.01,yMax:hi+.01,
      yTicks:Array.from({length:5},(_,j)=>lo+(hi-lo)*j/4),precision:2,
    }));
  const matrix=names.map(name=>[
    familyNames[name],...years.map(year=>{
      const r=data.validation.find(d=>d.model===name&&d.year===year);
      return r?.stable?format(r[score],4):"Instável";
    }),
  ]);
  pane.append(table(["Modelo",...years.map(String)],matrix),
    make("p","Cada ano é estimado com modelos treinados apenas nos anos anteriores. As curvas dos dois GAMs quase coincidem. A tabela mostra os valores e identifica os ajustes instáveis.",{class:"meta"}));
  pane.append(make("h3","Óbitos por dia · observado e estimado no ano reservado"));
  fittedMonthly(pane,data,"validacao");
}

function modelFit(pane,data) {
  const adjustment=data.fit.find(r=>r.model===modelState.family);
  const highlights=make("div",undefined,{class:"model-summary"});
  const summary=[
    ["Dias no ajuste",format(adjustment.days)],
    ["AIC do ajuste",adjustment.stable?format(adjustment.aic,2):"Instável"],
    ["RR por 10 µg/m³",adjustment.stable?format(adjustment.rr,3):"Instável"],
    ["IC 95% de Wald",adjustment.stable?format(adjustment.lo,3)+"–"+format(adjustment.hi,3):"—"],
  ];
  for(const [name,value] of summary) {
    const item=make("div"); item.append(make("span",name),make("strong",value)); highlights.append(item);
  }
  pane.append(highlights,make("h3","Óbitos por dia · observado e ajustado"));
  fittedMonthly(pane,data,"ajuste");
  pane.append(make("p","A série usa médias nos mesmos dias de cada mês. O AIC compara ajuste e complexidade entre modelos estáveis. A validação é feita em anos reservados.",{class:"meta"}),
    table(["Modelo","AIC","Dispersão adicional α","Situação"],data.fit.map(r=>[familyNames[r.model],
      r.stable?format(r.aic,2):"—",r.alpha===null?"—":format(r.alpha,5),r.stable?"Estável":"Convergência instável"])));
}

function renderHealthModels(pane) {
  const all=results.healthModels;
  if(state.product==="Guia_modelos") {
    const article=make("article",undefined,{class:"model-guide"});
    article.innerHTML=all.guide;
    pane.append(article);
    return;
  }
  const validating=state.product==="Validacao_modelos";
  const selection=make("div",undefined,{class:"profile-controls model-controls"});
  selection.append(modelPicker("Poluente","pollutant",pollutants,pane),
                   modelPicker("Modelo na série mensal","family",familyNames,pane));
  if(validating) selection.append(modelPicker("Medida de erro","metric",scoreNames,pane));
  pane.append(make("p",validating
    ?"Avaliação retrospectiva de 2022 a 2025, com poluição e meteorologia observadas nos dias de teste. O SIM de 2025 é preliminar."
    :"Causas não externas entre residentes. Os quatro modelos usam os mesmos dias para cada poluente, com a exposição do dia e do anterior.",{class:"meta"}),
    selection);
  const data=all[modelState.pollutant];
  if(validating) modelValidation(pane,data);
  else modelFit(pane,data);
  pane.append(files([["Tabelas de ajuste (CSV)","Comparacao_modelos_ajuste.csv"],
    ["Validação por ano (CSV)","Comparacao_modelos_validacao.csv"],["Séries mensais (CSV)","Comparacao_modelos_series_mensais.csv"],
    ["Diagnóstico GAM (CSV)","Comparacao_modelos_GAM_diagnostico.csv"]]));
}
