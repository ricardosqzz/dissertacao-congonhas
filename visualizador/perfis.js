const stationNames = {basilica:"Basílica","j-prof":"Jardim Profeta","lobo-leite":"Lobo Leite",matriz:"Matriz",motas:"Motas","n-plat":"Nova Plataforma",pires:"Pires"};
const fitNames = {testado:"Fator testado",aguardando_POST:"Aguardando a simulação nas estações",
  sinal_insuficiente:"Fator unitário · sinal fraco",fora_do_ajuste_direto:"Fora do ajuste direto"};
let selectedStation = "";
let selectedGroup = "ALL";

function traceChart(series, name) {
  const items = series.filter(s => s.values?.some(v => v !== null));
  const x = h => 58+h*26.2;
  const rawMax = Math.max(1,...items.flatMap(s=>s.values.filter(v=>v!==null)));
  const stepSize = 10 ** Math.floor(Math.log10(rawMax/4));
  const step = Math.ceil(rawMax/(4*stepSize))*stepSize;
  const maximum = step*4;
  const y = v => 239-v/maximum*202;
  const svg = node("svg",{viewBox:"0 0 696 274",class:"hourly-chart",role:"img","aria-label":name});
  svg.append(node("title",{},name));
  const night = {"fill":"var(--well)","stroke":"none"};
  svg.append(node("rect",{x:x(0),y:37,width:x(5.5)-x(0),height:202,...night}),
             node("rect",{x:x(21.5),y:37,width:x(23)-x(21.5),height:202,...night}));
  for (let i=0;i<=4;i++) {
    svg.append(node("line",{x1:x(0),x2:x(23),y1:y(i*step),y2:y(i*step),stroke:"var(--line)"}),
               node("text",{x:51,y:y(i*step)+4,"text-anchor":"end"},format(i*step,2)));
  }
  for (const h of [0,3,6,9,12,15,18,21,23]) {
    svg.append(node("text",{x:x(h),y:258,"text-anchor":"middle"},String(h).padStart(2,"0")));
  }
  svg.append(node("text",{x:x(0),y:21},"Concentração (µg/m³)"),
             node("text",{x:x(23),y:21,"text-anchor":"end"},"Hora no modelo"));
  for (const {values,color,dash} of items) {
    let drawing = false;
    const d = values.map((value,i) => {
      if (value===null) { drawing=false; return ""; }
      const command = (drawing ? "L" : "M") + x(i) + " " + y(value);
      drawing = true;
      return command;
    }).join(" ");
    svg.append(node("path",{d,fill:"none",stroke:color,"stroke-width":2.6,
                           "stroke-linejoin":"round","stroke-dasharray":dash||""}));
    values.forEach((value,h)=>{
      if (value === null) return;
      const point = node("circle",{cx:x(h),cy:y(value),r:2.2,fill:color});
      point.append(node("title",{},String(h).padStart(2,"0")+" h · "+format(value,3)+" µg/m³"));
      svg.append(point);
    });
  }
  const figure = make("figure",undefined,{class:"profile-figure"});
  const legend = make("figcaption",undefined,{class:"profile-legend"});
  for(const {label,color} of items) {
    const key = make("span",label);
    key.style.setProperty("--swatch-color",color);
    legend.append(key);
  }
  figure.append(svg,legend);
  return figure;
}

function adjustment(pane) {
  const pol = state.period;
  const data = results.adjustment[pol];
  const stationIds = Object.keys(data.stations);
  if (!stationIds.includes(selectedStation)) selectedStation = stationIds[0];
  const selectors = make("div",undefined,{class:"profile-controls"});
  function select(label, items, value, action) {
    const el = make("label",label);
    const input = make("select",undefined,{"aria-label":label});
    for (const [id,text] of items) input.append(make("option",text,{value:id}));
    input.value = value;
    input.onchange = () => { action(input.value); pane.replaceChildren(); adjustment(pane);
      [...pane.querySelectorAll("select")].find(item=>item.getAttribute("aria-label")===label)?.focus();
    };
    el.append(input);
    selectors.append(el);
  }
  select("Estação",stationIds.map(s=>[s,stationNames[s]||s]),selectedStation,s=>{selectedStation=s;});
  const st = data.stations[selectedStation];
  const facility = Object.keys(st.groups).filter(g=>g!=="ALL").sort();
  if (!["ALL",...facility].includes(selectedGroup)) selectedGroup = "ALL";
  select("Grupo emissor",[["ALL","ALL · todas as fontes"],...facility.map(g=>[g,g+" · "+(data.groups[g]?.name||g)])],selectedGroup,g=>{selectedGroup=g;});
  const status = {
    em_processamento:"A simulação que separa as fontes elegíveis está em processamento. As curvas a seguir mostram os perfis de referência. Fator 1 indica a entrada vigente.",
    previa_favoravel:"O teste preliminar dos grupos com POST já isolado reduziu os erros de forma em 2023. As contribuições das outras fontes elegíveis estão em processamento.",
    previa_manter_base:"O teste preliminar dos grupos com POST já isolado não atendeu aos dois critérios de desempenho em 2023. As contribuições das outras fontes elegíveis estão em processamento.",
    recomposicao_favoravel:"O teste nas estações reduziu o erro noturno e o erro no conjunto das horas de 2023, com aumento durante o dia. Os mapas territoriais usam a modelagem-base.",
    manter_base:"A recomposição não atendeu aos dois critérios de desempenho em 2023. O cenário-base permanece como referência.",
    sinal_insuficiente:"A contribuição das fontes elegíveis foi insuficiente para ajustar fatores por grupo.",
  }[data.status];
  pane.append(make("p",status,{class:"profile-status"}));
  const rmse = (block,scenario) => {
    const values = data.metrics.filter(r=>r.block===block&&r.scenario===scenario).map(r=>r.rmse);
    return values.length ? values.reduce((a,b)=>a+b,0)/values.length : null;
  };
  if (rmse("Noite","ajuste")!==null) {
    const pairs = [["RMSE noturno","Noite"],["RMSE diurno","Dia"]].map(([name,block])=>
      [name,format(rmse(block,"base"),1),format(rmse(block,"ajuste"),1)]);
    pane.append(table(["Média entre estações · 2023","Base (µg/m³)","Teste (µg/m³)"],pairs));
  }
  pane.append(selectors);
  const obs = {label:"Observado",color:"var(--prof-obs)",values:st.observed};
  const base = {label:"AERMOD · base",color:"var(--prof-base)",values:st.base};
  const adjusted = {label:"AERMOD · recomposição de teste",color:"var(--prof-adjusted)",dash:"6 4",values:st.adjusted};
  pane.append(make("h3","Todas as fontes e estação"),
              make("p",st.year+" · "+format(st.hours)+" horas pareadas. A faixa sombreada indica 22–05 h.",{class:"meta"}),
              traceChart([obs,base,adjusted],"Médias por hora no receptor da estação e observações"));
  if (st.recentHours) {
    const recent = make("details");
    recent.append(make("summary","Perfil observado recente · 2024–2025"),
      make("p",format(st.recentHours)+" horas válidas. A curva descreve o período posterior à modelagem e fica fora da comparação pareada.",{class:"meta"}),
      traceChart([{...obs,label:"Observado · 2024–2025",values:st.recent}],"Perfil observado recente"));
    pane.append(recent);
  }
  if (selectedGroup !== "ALL") {
    const g = st.groups[selectedGroup], f = data.groups[selectedGroup];
    pane.append(make("h3","Contribuição modelada · "+selectedGroup),traceChart([
      {...base,label:"Grupo completo · 2021–2023",values:g.base},
      {...base,label:"Fontes elegíveis · "+st.year,color:"var(--prof-obs)",values:g.static},
      {...adjusted,label:"Fontes elegíveis ajustadas · "+st.year,values:g.adjusted},
    ],"Média por hora do grupo modelado"));
    pane.append(make("p",
      (g.distance==null?"Distância indisponível":format(g.distance,2)+" km da estação "+(g.distanceBasis==="referencia_aermod"?"ao ponto de referência modelado mais próximo":"à geometria mais próxima do grupo"))+
      ". A estação registra o conjunto das contribuições e as condições de dispersão.",{class:"meta"}));
    if (g.share!=null) pane.append(make("p",format(g.share,2)+"% da média modelada de ALL nas horas pareadas de 2021–2023. Os grupos auxiliares podem se sobrepor.",{class:"meta"}));
    if (f) pane.append(table(["Grupo","Fontes elegíveis","Fator noturno","Fator diurno","Situação"],
      [[selectedGroup,format(f.sources),format(f.night,3),format(f.day,3),fitNames[f.status]]]));
  }
  const test = data.metrics.filter(r=>r.station===selectedStation);
  if (test.length) {
    pane.append(make("h3",st.adjusted ? "Desempenho fora do ajuste · 2023" : "Erro do cenário-base · 2023"),
      table(["Faixa horária","Cenário","Horas","RMSE (µg/m³)","Viés (µg/m³)","RMSE de forma"],
        test.map(r=>[r.block,r.scenario,format(r.hours),format(r.rmse,2),format(r.bias,2),format(r.shape,3)])));
  }
  const rows = Object.values(data.groups).filter(f=>f.group!=="ALL").map(f=>[f.group,format(f.sources),
    f.nearest==null?"—":(stationNames[f.nearest]||f.nearest)+" · "+format(f.nearestKm,2)+" km"+(f.distanceBasis==="referencia_aermod"?" (referência modelada)":""),
    format(f.night,3),format(f.day,3),fitNames[f.status]]);
  const all = make("details");
  all.append(make("summary","Fatores e estações mais próximas por grupo"),
    table(["Grupo","Fontes elegíveis","Estação mais próxima","Fator noturno","Fator diurno","Situação"],rows));
  pane.append(all,files([["Fatores por grupo (CSV)","Fatores_ajuste.csv"],["Validação (CSV)","Validacao_ajuste.csv"],
                         ["Método e referências","Nota_ajuste_horario.md"]]));
}
