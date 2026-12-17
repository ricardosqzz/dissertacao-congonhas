"use strict";
const D = window.CONGONHAS_DATA;
const results = window.CONGONHAS_RESULTS;
const NS = "http://www.w3.org/2000/svg";
const dirs = ["N","NE","L","SE","S","SO","O","NO"];
const names = ["Norte","Nordeste","Leste","Sudeste","Sul","Sudoeste","Oeste","Noroeste"];
const colors = ["#BBDDE5","#77B8C3","#318EAA","#075A7A","#D59838","#B14739"];
const $ = id => document.getElementById(id);
const modes = {epa:"1 · Observado + modelado", geral:"2 · Modelagem-base", ajuste:"3 · Ajuste horário", direcional:"Por vento", sintese:"Síntese e testes", saude:"Avaliação sanitária"};
const periodNames = {"1h":"Máximo de 1 h","24h":"Máximo de 24 h",anual:"Média anual trienal",conjunto:"Indicadores conjuntos",resumo:"Resumo"};
const periodButtons = {"1h":"1 h", "24h":"24 h", anual:"Média anual", conjunto:"Indicadores conjuntos"};
const keys = ["mode","period","product","direction"];
const defaults = {mode:"geral",period:"anual",product:"Concentracoes",direction:"N"};
const state = {...defaults, zoom:100};
let currentMap;
let paperMap = false;
let previousMode;

function readLink() {
  const hash = new URLSearchParams(location.hash.slice(1));
  for (const key of keys) state[key] = hash.get(key) || defaults[key];
}
function node(tag,attrs={},text){const el=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))el.setAttribute(k,v);if(text!==undefined)el.textContent=text;return el}
function xy(a,r){return [160+Math.sin(a*Math.PI/180)*r,160-Math.cos(a*Math.PI/180)*r]}
function wedge(a,b,r0,r1){const p=xy(a,r1),q=xy(b,r1),s=xy(b,r0),t=xy(a,r0);return `M ${p} A ${r1} ${r1} 0 0 1 ${q} L ${s} A ${r0||.001} ${r0||.001} 0 0 0 ${t} Z`}
function selectDirection(i) {
  state.mode = "direcional";
  state.direction = dirs[i];
  if (!D.catalog.some(row => row.mode === "direcional" && row.period === state.period)) state.period = "24h";
  sync(true);
}
function rose(){const svg=$('rose');svg.replaceChildren();const max=Math.ceil(Math.max(...D.wind.histogram.map(r=>r.reduce((a,b)=>a+b,0)))/D.wind.valid_hours*100/5)*5,r=115,scale=r/max,chosen=state.mode==='direcional'?dirs.indexOf(state.direction):-1;
for(let v=5;v<=max;v+=5)svg.append(node('circle',{cx:160,cy:160,r:v*scale,fill:'none',stroke:'var(--line)','stroke-width':.8}));
for(let i=0;i<12;i++){const lo=i*30-15,hi=i*30+15,cuts=[lo,hi];if(chosen>=0)for(const offset of [-360,0,360])for(const edge of [chosen*45-22.5+offset,chosen*45+22.5+offset])if(edge>lo&&edge<hi)cuts.push(edge);cuts.sort((a,b)=>a-b);for(let k=0;k<cuts.length-1;k++){let sum=0;const a=cuts[k],b=cuts[k+1],active=chosen<0||Math.abs(((((a+b)/2-chosen*45)+540)%360)-180)<22.50001;for(let j=0;j<6;j++){const val=D.wind.histogram[i][j]/D.wind.valid_hours*100;svg.append(node('path',{d:wedge(a,b,sum*scale,(sum+val)*scale),fill:active?colors[j]:'var(--rose-off)',stroke:'var(--surface)','stroke-width':.6}));sum+=val}}}
for(let i=0;i<8;i++){const g=node('g',{role:'button',tabindex:'0','aria-label':'Vento de '+names[i],'aria-pressed':String(i===chosen),'data-direction':dirs[i]});g.append(node('path',{d:wedge(i*45-22.5,i*45+22.5,0,r+18),fill:'transparent',stroke:i===chosen?'var(--accent)':'none','stroke-width':1.2}));const p=xy(i*45,r+35);g.append(node('text',{x:p[0],y:p[1]+5,'text-anchor':'middle',fill:i===chosen?'var(--accent)':'var(--muted)','font-size':17,'font-weight':i===chosen?'bold':'normal'},dirs[i]));g.addEventListener('click',()=>selectDirection(i));g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();selectDirection(i)}});svg.append(g)}}

function label(product) {
  const {mode} = state;
  if (product === "Regioes_gestao") return mode === "geral"
    ? "Regiões propostas de gestão" : "Regiões relativas por vento";
  if (product === "Cobertura_prioridades" && mode === "geral") return "Cobertura do quintil superior";
  return D.labels[product] || product.replaceAll("_"," ");
}

function productGroup(product) {
  if (["saude","sintese","epa","ajuste"].includes(state.mode)) return "";
  if (["Concentracoes","Quintis","Quintis_referencia_comum"].includes(product)) return "Concentrações";
  if (["Regioes_gestao","Cobertura_prioridades","Grupo_predominante"].includes(product)) return "Gestão e fontes";
  if (["Moran_local","Moran_bivariado","Emissao_concentracao","Limiares","Estabilidade_limiares"].includes(product)) return "Análise espacial";
  return "Perfis e comparações";
}

function buttons(id, values, caption) {
  const target = $(id);
  const nodes = values.map(value => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "button";
    button.dataset.value = value;
    button.textContent = caption(value);
    const active = state[id] === value || (id === "mode" && value === "geral" && state.mode === "direcional");
    button.setAttribute("aria-pressed",String(active));
    button.addEventListener("click", () => {
      if (id === "mode" && value === "saude" && state.mode !== "saude") state.period = "conama";
      if (id === "mode" && value === "geral" && state.period === "resumo") state.period = "anual";
      state[id] = value;
      sync(true);
    });
    return button;
  });
  if (id !== "product") {
    target.replaceChildren(...nodes);
    return;
  }
  const groups = new Map();
  for (const button of nodes) {
    const group = productGroup(button.dataset.value);
    if (!groups.has(group)) groups.set(group,[]);
    groups.get(group).push(button);
  }
  target.replaceChildren(...[...groups].flatMap(([group, items]) => [
    ...(group ? [make("span",group,{class:"result-group"})] : []), ...items,
  ]));
}

const sanitaryStages = ["PI-1","PI-2","PI-3","PI-4","PF"];
const sihPanels = {
  SihSerie:["Série e cobertura","serie","O SIH/SUS registrou 3.008 internações respiratórias e 3.269 circulatórias de residentes de Congonhas em 2018–2025. São eventos financiados pelo SUS. Uma pessoa pode ter sido internada mais de uma vez."],
  SihRR:["Associações e valores de p","associacao","Os intervalos robustos de 95% das quatro razões de taxas de referência incluem 1. Após a correção de Holm, os quatro valores de p foram iguais a 1. A análise não identificou um aumento ou uma redução consistente dessas contagens com a exposição."],
  SihResp:["Resíduos · respiratórias","residuos-respiratorias","Os gráficos comparam quantis, autocorrelação e frequências simuladas com os dados. A dependência residual em torno de 19 dias motivou uma análise com janela de covariância mais longa."],
  SihCirc:["Resíduos · circulatórias","residuos-circulatorias","A dispersão de Pearson de cerca de 1,27 a 1,28 supera o valor esperado de 1 sob a hipótese de Poisson. Os testes incluíram modelos de distribuição binomial negativa."],
  SihFamResp:["Modelos · respiratórias","familias-respiratorias","A comparação reúne modelos lineares generalizados e aditivos com duas distribuições para as contagens. O AIC informa o ajuste nos dias usados na estimação."],
  SihFamCirc:["Modelos · circulatórias","familias-circulatorias","A associação inversa com MP₂,₅ em alguns ajustes dependeu da especificação. A análise de referência com incerteza robusta não sustenta uma interpretação protetora."],
  SihValid:["Validação temporal","validacao","Cada ano de 2022 a 2025 foi avaliado a partir dos anteriores. A variação do erro ao incluir o poluente ficou entre −2,48% e +0,50%. As diferenças pequenas e variáveis entre anos limitam o uso preditivo."],
};

function sihDetails(el) {
  const [label,asset,reading]=sihPanels[state.product];
  el.append(make("p","Análise exploratória pelo roteiro de Iara da Silva. Dados obtidos diretamente do SIH/SUS por município de residência, data de admissão e diagnóstico principal. Causas respiratórias J00–J99 e circulatórias I00–I99.",{class:"meta"}),
    make("img",undefined,{src:"dados/sih-"+asset+".webp",alt:label+" de internações em Congonhas",class:"health-chart"}),
    make("p",reading));
  if (state.product==="SihRR") el.append(table(["Desfecho","Poluente","Dias","RR por 10 µg/m³","IC 95% robusto","p bruto"],[
    ["Respiratório","MP₁₀","2.351","1,015","0,973–1,059","0,497"],
    ["Respiratório","MP₂,₅","2.205","1,068","0,942–1,210","0,305"],
    ["Circulatório","MP₁₀","2.351","1,000","0,955–1,048","0,989"],
    ["Circulatório","MP₂,₅","2.205","0,959","0,820–1,121","0,597"]
  ]));
  el.append(files([["Método e resultados do SIH (PDF)","Texto_internacoes_SIH_2018_2025.pdf"],["Totais anuais (CSV)","SIH_totais_anuais.csv"]]));
}

const healthProducts = {
  conama:{Andreao:"Estimativas por etapa", ...Object.fromEntries(sanitaryStages.map(s=>["Conama_mapa_"+s,"Mapa · "+s]))},
  sih:Object.fromEntries(Object.entries(sihPanels).map(([key,entry])=>[key,entry[0]])),
  resumo:{Exploracao:"Série bruta e cobertura", Descritiva:"Estatística descritiva", SIM:"Contagens anuais"},
  serie:{distribuicoes:"Histogramas e boxplots", residuos:"Resíduos e Q–Q", historico:"Série ajustada", GLM:"Estimativas de associação", validacao:"Ganho com a exposição"},
  modelos:{Ajuste_modelos:"Ajuste dos modelos", Validacao_modelos:"Validação por ano", Guia_modelos:"Guia de leitura"},
  anual:{Metas:"Metas anuais e fração evitável"},
  "24h":{Metas_diarias:"Metas diárias por estação", Episodios518:"Triagem pela Resolução 518"},
};
const healthTabs = {conama:"Andreão · Conama",sih:"Internações · SIH",resumo:"Mortalidade · SIM",serie:"SIM · associação",
  modelos:"SIM · modelos",anual:"Cobertura anual","24h":"Metas diárias e episódios"};
const managementCaption = "As cores classificam as células de Voronoi. Os limites finos mostram as 311 zonas do Plano Diretor. A prioridade combina Q5 de concentração e densidade a partir de 880 hab/km². A faixa superior de emissão indica controle de fontes e os dois papéis podem coexistir.";

function sync(remember=false) {
  const focus = document.activeElement;
  const buttonGroup = focus?.dataset.value && focus.parentElement.id;
  const buttonValue = focus?.dataset.value;
  const focusedDirection = focus?.dataset.direction;
  if (!Object.hasOwn(modes,state.mode)) state.mode = defaults.mode;
  if (!dirs.includes(state.direction)) state.direction = "N";
  const health = state.mode === "saude";
  const hourly = state.mode === "ajuste";
  const rows = D.catalog.filter(x => x.mode === state.mode);
  const periods = hourly ? ["PM10","PM25"] : health ? Object.keys(healthProducts) : [...new Set(rows.map(x => x.period))];
  if (!periods.includes(state.period)) state.period = periods[0];
  const available = rows.filter(x => x.period === state.period);
  const products = hourly ? ["Perfis_horarios"] : health ? Object.keys(healthProducts[state.period]) : [...new Set(available.map(x => x.product))];
  if (!products.includes(state.product)) state.product = products[0];
  buttons("mode",["epa","geral","ajuste"],value => modes[value]);
  buttons("period",periods,value => hourly ? pollutants[value] : health ? healthTabs[value] : (periodButtons[value] || periodNames[value] || value));
  $("periodControl").hidden = periods.length === 1;
  $("productControl").hidden = hourly || (health && products.length === 1);
  buttons("product",products,health ? value => healthProducts[state.period][value] : label);
  const entry = available.find(x => x.product === state.product && (state.mode !== "direcional" || x.direction === state.direction));
  render(entry,health,hourly);
  renderReading();
  $("wind").hidden = !["direcional","geral"].includes(state.mode);
  if (!$("wind").hidden) {
    if (previousMode !== state.mode && state.mode === "direcional") $("wind").open = true;
    renderWind();
  }
  previousMode = state.mode;
  if (buttonGroup) {
    [...$(buttonGroup).children].find(b => b.dataset.value === buttonValue)?.focus({preventScroll:true});
  } else if (focusedDirection) {
    $("rose").querySelector(`[data-direction="${focusedDirection}"]`)?.focus({preventScroll:true});
  }
  const params = new URLSearchParams(Object.fromEntries(keys.map(key => [key,state[key]])));
  const hash="#"+params;
  try {
    if (hash!==location.hash) {
      if (remember) history.pushState(null,"",hash);
      else history.replaceState(null,"",hash);
    }
  } catch {}
}

const format = (n, digits = 0) => typeof n === "number"
  ? n.toLocaleString("pt-BR",{maximumFractionDigits:digits}) : (n ?? "—");
const pollutants = {PM10:"MP₁₀",PM25:"MP₂,₅"};

function make(tag, text, attrs={}) {
  const el = document.createElement(tag);
  for (const [key,value] of Object.entries(attrs)) el.setAttribute(key,value);
  if (text !== undefined) el.textContent = text;
  return el;
}

function table(headers,rows) {
  const out = make("div",undefined,{class:"table-wrap"});
  const t = make("table");
  const head = t.createTHead().insertRow();
  headers.forEach((h,i) => head.append(make("th",h,{scope:"col",class:i ? "number" : ""})));
  const body = t.createTBody();
  rows.forEach(values => {
    const row = body.insertRow();
    values.forEach((v,i) => {
      row.append(make(i ? "td" : "th",v,i ? {class:"number"} : {scope:"row"}));
    });
  });
  out.append(t);
  return out;
}

function files(links) {
  const el = make("div",undefined,{class:"files"});
  for (const [name,path] of links) el.append(make("a",name,{href:"dados/"+path,download:""}));
  return el;
}

function management() {
  const el = $("results");
  const data = results.management[state.period];
  const rows = results.roles.map(role => [role,...Object.keys(pollutants).map(p =>
    format(data[p].roles[role] || 0)+" · "+format(data[p].area[role],1)+" km²")]);
  el.append(make("h3","Células e área por papel de gestão"),table(["Papel","MP₁₀","MP₂,₅"],rows));
  const stats = Object.keys(pollutants).map(p => {
    const m = data[p];
    return [pollutants[p],format(m.pop),format(m.changed),format(m.overlap),format(m.min_agreement,1)+"%"];
  });
  el.append(table(["Poluente","População nas prioridades","Mudanças de papel","Com ambos os papéis","Concordância mínima"],stats));
  el.append(make("p","As mudanças são medidas em relação à classificação inicial por célula. A concordância compara os cortes alternativos de densidade.",{class:"meta"}));
  el.append(files([
    ["Classes e densidade (CSV)","classificacao_celulas.csv"],["Áreas e população (CSV)","resumo_celulas.csv"],
    ["Interseção com as zonas (CSV)","interseccao_por_zona.csv"],["Sensibilidade (CSV)","sensibilidade_voronoi.csv"],["Contribuições ABC (CSV)","ABC_voronoi.csv"],
  ]));
}

function healthBenefits(pane) {
  pane.append(make("p","Cenários de mortalidade com linha de base de 2024. A média anual observada de 2023–2025 foi aplicada nas zonas cobertas. A avaliação de 24 h soma benefícios apenas em pares diários elegíveis de 2024.",{class:"meta"}));
  pane.append(make("img",undefined,{src:"dados/Andreao_etapas_Conama.webp",class:"health-chart",
    alt:"Estimativas de óbitos potencialmente evitáveis em todas as cinco etapas, separadas por duração e poluente."}));
  for (const [duration,title] of [["anual","Exposição de longo prazo · pessoas de 30 anos ou mais"],["24h","Exposição de curto prazo · todas as idades"]]) {
    pane.append(make("h3",title));
    const rows = results.benefits.filter(x=>x.duration===duration).map(r=>[
      pollutants[r.pollutant]+" · "+r.stage,format(r.goal),format(r.coverage,1)+"%",
      format(r.count,2),format(r.lo,2)+" a "+format(r.hi,2),
    ]);
    pane.append(table(["Poluente e etapa","Meta (µg/m³)","Cobertura","Óbitos potencialmente evitáveis","Faixa pelo risco relativo"],rows));
  }
  pane.append(make("p","A cobertura é a população de 30 anos ou mais com exposição atribuída no anual, ou os pares de dias no cenário de 24 h. As estimativas das etapas, dos poluentes e das durações se sobrepõem e devem ser lidas individualmente.",{class:"meta"}));
  pane.append(files([["Cenários e parâmetros (CSV)","Cenarios_Andreao_Conama.csv"],["Figura (PDF)","Andreao_etapas_Conama.pdf"],
    ["Método e fontes dos dados","Protocolo_Andreao_Conama.md"]]));
}

function healthExploration(el) {
  el.append(make("p","Congonhas, 2018–2025. Óbitos não fetais por residência e data de ocorrência, extraídos do SIM/DATASUS. O arquivo de 2025 é preliminar. As internações são analisadas separadamente no painel do SIH/SUS.",{class:"meta"}));
  if (state.product === "Exploracao") {
    el.append(make("img",undefined,{src:"dados/Saude_exploracao_2018_2025.webp",class:"health-chart",
      alt:"Série mensal de mortalidade, médias de concentração e cobertura da amostra dos modelos entre 2018 e 2025."}));
    el.append(make("p","A faixa bege identifica 2025. As médias de concentração são exibidas com pelo menos dois terços dos dias elegíveis no mês. Lacunas foram mantidas. O painel inferior mostra a cobertura efetiva da regressão.",{class:"meta"}));
  } else if (state.product === "Descritiva") {
    const rows=results.healthDescriptive.map(r=>[r.variavel,format(Number(r.n)),format(Number(r.ausentes)),
      format(Number(r.media),2)+" ± "+format(Number(r.dp),2),format(Number(r.mediana),2),
      [r.p25,r.p75].map(v=>format(Number(v),2)).join(" a "),format(Number(r.maximo),2)]);
    el.append(table(["Variável · calendário completo","N","Ausentes","Média ± DP","Mediana","P25 a P75","Máximo"],rows));
  } else {
    el.append(table(["Ano","Óbitos não fetais","Causas não externas","Circulatórias/respiratórias","Dias no ajuste MP₁₀","Dias no ajuste MP₂,₅"],
      results.healthYears.map(r=>[r.ano+(r.ano==="2025"?" (preliminar)":""),
        ...[r.nao_fetais,r.nao_externas,r.cardiorrespiratorias,r.dias_analise_PM10,r.dias_analise_PM25].map(n=>format(Number(n)))])));
  }
  el.append(files([["Estatística descritiva (CSV)","Saude_estatistica_descritiva.csv"],
    ["Séries mensais (CSV)","Saude_exploratoria_mensal.csv"],["Contagens anuais (CSV)","mortalidade_serie_resumo_anual.csv"],
    ["Disponibilidade por estação (CSV)","Monitoramento_quadrimestres_2018_2025.csv"],
    ["Figura exploratória (PDF)","Saude_exploracao_2018_2025.pdf"],["Método e referências","Metodo_serie_temporal.md"]]));
}

function healthDetails() {
  const el = $("results");
  if (state.period === "sih") return sihDetails(el);
  if (state.period === "modelos") {
    renderHealthModels(el);
  } else if (state.period === "conama") {
    if (state.product === "Andreao") {
      healthBenefits(el);
      return;
    }
    const stage = state.product.slice("Conama_mapa_".length);
    el.append(make("p","Média anual observada em 2023–2025. Os trechos coloridos pertencem a zonas com população estimada e ficam no raio de 4 km de uma estação elegível para o poluente. A cor indica a fração potencialmente evitável sob a meta selecionada. A área sem preenchimento fica fora desse recorte.",{class:"meta"}));
    const summary = results.healthMaps.filter(r=>r.stage===stage).map(r=>[
      pollutants[r.pollutant],format(r.zones),format(r.area,1)+" km²",format(r.max,2)+"%"
    ]);
    el.append(table(["Poluente","Zonas elegíveis","Área recortada","Fração máxima"],summary),
      files([["Mapa vetorial (PDF)","Conama_anual_"+stage+".pdf"],
             ["Frações e áreas (CSV)","Fracao_conama_cobertura_4km.csv"],
             ["Método e fontes","Protocolo_Andreao_Conama.md"]]));
  } else if (state.period === "anual") {
    el.append(make("p","Rede elegível de 2023 a 2025. A quantidade de zonas indica onde a média atribuída teria redução ao aplicar cada meta. As frações máximas de MP₂,₅ são estimativas condicionais de cenário.",{class:"meta"}));
    const rows = results.annual.map(({pollutant,stage,standard,observed,reduction,fraction}) =>
      [pollutants[pollutant]+" · "+stage,format(standard,1),format(observed),format(reduction),format(fraction,2)]);
    el.append(table(["Poluente e etapa","Meta (µg/m³)","Zonas observadas","Com redução","Fração máx. (%)"],rows));
    el.append(files([["Resumo anual (CSV)","resumo_anual.csv"],["Padrões de referência (CSV)","referencias_conama_506.csv"],["Protocolo DATASUS","Protocolo_DATASUS.md"]]));
  } else if (state.period === "24h" && state.product === "Episodios518") {
    const rows=Object.keys(pollutants).flatMap(p=>["Atenção","Alerta","Emergência"].map(level=>{
      const r=results.episodes.find(x=>x.pol===p && x.level===level);
      return [pollutants[p]+" · "+r.level,format(r.limit),format(r.valid),format(r.exceed)];
    }));
    el.append(make("p","Triagem retrospectiva de 2018 a 2025. A contagem é de dias-estação acima de cada referência de 24 h e é cumulativa entre níveis. A declaração oficial exige as condições do art. 5º, incluindo a previsão para as 24 h seguintes e a elegibilidade espacial da estação.",{class:"meta"}),
      table(["Poluente e nível","Referência (µg/m³)","Dias-estação válidos","Dias-estação acima"],rows),
      files([["Por estação e ano (CSV)","Triagem_Quadro_Conama_518.csv"]]),
      make("a","Resolução Conama nº 518/2026",{href:"https://conama.mma.gov.br/index.php?option=com_sisconama&task=arquivo.download&id=864"}));
  } else if (state.period === "24h") {
    el.append(make("p","Cada linha soma dias-estação acima da meta de 24 h. Um mesmo dia pode aparecer em várias estações. Cada comparação usa as médias diárias válidas." ,{class:"meta"}));
    el.append(table(["Poluente e etapa","Meta (µg/m³)","Estações","Dias-estação válidos","Dias-estação acima"],results.daily.map(row => [pollutants[row.pollutant]+" · "+row.stage,format(row.standard,1),format(row.stations),format(row.valid),format(row.exceed)])));
    el.append(files([["Cenários por estação (CSV)","cenarios_diarios_estacoes.csv"],["Padrões de referência (CSV)","referencias_conama_506.csv"]]));
  } else if (state.period === "serie") {
    if (state.product !== "GLM") {
      healthDiagnostics(el);
      return;
    }
    el.append(make("p","Congonhas, 2018–2025. Associação exploratória por aumento de 10 µg/m³ na média observada do dia de ocorrência e do anterior. A regressão considera tendência, sazonalidade, dia da semana, temperatura e umidade.",{class:"meta"}));
    const endpoints = {nao_externas:"Causas não externas",cardiorrespiratorias:"Circulatórias e respiratórias"};
    const rows = results.epidemiology.map(r => [
      pollutants[r.pollutant]+" · "+endpoints[r.endpoint],format(r.days),format(r.events),
      format(r.rr,3),format(r.lo,3)+" a "+format(r.hi,3),
    ]);
    el.append(table(["Poluente e desfecho","Dias","Óbitos","RR","IC 95% robusto"],rows));
    el.append(make("p","Avalie o intervalo de confiança e a estabilidade entre especificações. Ao excluir 2025, os intervalos dos dois poluentes incluem RR = 1. As estimativas locais ficam separadas dos cenários de óbitos evitáveis.",{class:"meta"}));
    el.append(make("img",undefined,{src:"dados/RR_mortalidade_particulas.svg",class:"health-chart",
      alt:"Razões de risco e intervalos por poluente e especificação, com linha de referência em um."}));
    el.append(files([["Modelos e diagnósticos (CSV)","regressao_mortalidade.csv"],
      ["Contagens anuais (CSV)","mortalidade_serie_resumo_anual.csv"],
      ["Figura (SVG)","RR_mortalidade_particulas.svg"],["Método e referências","Metodo_serie_temporal.md"]]));
  } else healthExploration(el);
}

function healthDiagnostics(el) {
  const diagnostic = {
    residuos: ["Diagnostico_residuos","As faixas do Q–Q e da autocorrelação vêm de simulações da distribuição de Poisson. Veja a tabela para a avaliação dos dias influentes e da dependência residual."],
    historico: ["Diagnostico_serie_historica","As médias mensais de óbitos observados e ajustados usam os mesmos dias em cada poluente. O gráfico inferior mostra a exposição usada pelo modelo. Meses com menos de 15 dias estão assinalados."],
    distribuicoes: ["Diagnostico_distribuicoes","O gráfico de frequências compara a contagem observada com a distribuição esperada. Os histogramas e boxplots mostram como variou o material particulado na amostra utilizada."],
    validacao: ["Diagnostico_validacao_temporal","Anos de teste de 2022 a 2025, com treino apenas nos anos anteriores. Valores negativos indicam redução do erro ao incluir MP. A melhora foi pequena e variou entre os anos. O SIM de 2025 é preliminar."],
  }[state.product];
  const [asset,caption] = diagnostic;
  el.append(make("p",caption,{class:"meta"}),make("img",undefined,{
    src:"dados/"+asset+".webp",class:"health-chart",alt:$("figureTitle").textContent,
  }));
  if (state.product === "validacao") {
    el.append(table(["Poluente","Ano de teste","Dias de teste","Mudança no desvio (%)"],
      results.validation.map(r=>[pollutants[r.pollutant],format(r.year),format(r.days),format(r.delta,2)])));
  }
  el.append(files([["Figura em PDF",asset+".pdf"],["Diagnósticos (CSV)","resumo_diagnosticos.csv"],
                   ["Validação (CSV)","validacao_temporal.csv"],["Método e referências","Metodo_serie_temporal.md"]]));
}

function paintMap() {
  if (!currentMap) return;
  const themed = results.darkMaps[currentMap.src];
  const dark = document.documentElement.dataset.theme === "dark";
  const darkPreview = dark && themed && !paperMap;
  const path = darkPreview ? themed : currentMap.src;
  $("mapPaper").hidden = !(dark && themed);
  $("mapPaper").textContent = paperMap ? "Fundo escuro" : "Fundo claro";
  $("stage").classList.toggle("paper",!darkPreview);
  if ($("map").getAttribute("src") !== path) $("map").src = path;
}

function render(entry,health,hourly) {
  $("status").textContent = "";
  $("figureTitle").textContent = hourly ? "Perfis horários · "+pollutants[state.period] : health ? healthProducts[state.period][state.product] : label(state.product);
  $("figureSub").textContent = hourly ? "Cenário de ajuste · comparação nas estações" : health ? ("Avaliação sanitária · Congonhas"+(state.period==="sih" ? " · Internações de residentes, 2018–2025" : ["resumo","serie","modelos"].includes(state.period) ? " · Mortalidade de residentes, 2018–2025" : "")) :
    (state.mode === "direcional" ? "Vento de "+names[dirs.indexOf(state.direction)] : modes[state.mode])+" · "+(periodNames[state.period] || state.period);
  const managed = state.mode === "geral" && state.product === "Regioes_gestao";
  const generalNetwork = state.mode === "geral" && state.product === "Cobertura_prioridades";
  $("caption").textContent = managed ? managementCaption : generalNetwork
    ? "Cobertura da rede sobre a mancha do quintil superior. O diagnóstico usa entornos de 4 km das estações elegíveis."
    : D.descriptions[state.product] || "";
  $("caption").hidden = health || hourly || !$("caption").textContent;
  currentMap = entry;
  $("canvas").classList.toggle("compact-map", state.product === "Conjunto_best_cluster_label" || state.product === "Conjunto_ward4_label");
  for (const id of ["stage","tools"]) $(id).hidden = !entry || hourly;
  const pane = $("results");
  pane.replaceChildren();
  pane.hidden = !(health || managed || hourly);
  if (hourly) { adjustment(pane); return; }
  if (health) healthDetails();
  if (health && !entry) return;
  if (!entry) { $("status").textContent = "Resultado indisponível neste recorte."; return; }
  paintMap();
  $("map").alt = $("figureTitle").textContent+" · "+$("figureSub").textContent;
  $("download").href = entry.src;
  if (managed) management();
}

function renderWind() {
  rose();
  const directional = state.mode === "direcional";
  $("completeWeather").setAttribute("aria-pressed",String(!directional));
  const sector = D.wind.sectors.find(x => x.direction === state.direction);
  const hours = directional ? sector.total_hours : D.wind.valid_hours;
  const days = directional ? sector.persistent_days : 1075;
  $("counts").replaceChildren(...[
    [hours,directional ? "horas no setor" : "horas válidas no triênio"],
    [days,directional ? "dias de vento persistente" : "dias elegíveis na referência"],
  ].map(([n,desc]) => {
    const box = make("div");
    box.append(make("strong",format(n)),make("p",desc));
    return box;
  }));
  $("warning").hidden = !(directional && state.period === "24h" && days < 10);
  $("warning").textContent = `A comparação entre máximos deve considerar os ${days} ${days===1 ? "dia persistente" : "dias persistentes"} deste recorte.`;
}

$("completeWeather").onclick = () => {
  if (state.mode === "geral") return;
  state.mode = "geral";
  sync(true);
};

function zoom(value) {
  state.zoom = Math.max(75,Math.min(200,value));
  $("less").disabled = state.zoom <= 75;
  $("more").disabled = state.zoom >= 200;
  $("zoomValue").textContent = state.zoom+"%";
  $("map").style.setProperty("--map-zoom",state.zoom/100);
}

$("less").onclick = () => zoom(state.zoom-25);
$("more").onclick = () => zoom(state.zoom+25);
$("zoomValue").onclick = () => zoom(100);
$("mapPaper").onclick = () => {paperMap = !paperMap; paintMap();};
new MutationObserver(paintMap).observe(document.documentElement,{attributeFilter:["data-theme"]});
$("map").onerror = () => {
  if (currentMap && $("map").getAttribute("src") !== currentMap.src) {
    paperMap = true;
    paintMap();
    return;
  }
  $("status").textContent = "Imagem não encontrada. Para leitura sem conexão, extraia o pacote completo.";
};
["0–0,5","0,5–1","1–2","2–3","3–5","5–10"].forEach((value,i) => {
  const span = make("span"), swatch = make("i",undefined,{class:"swatch"});
  swatch.style.background = colors[i];
  span.append(swatch,document.createTextNode(value));
  $("speeds").append(span);
});
window.addEventListener("hashchange", () => { readLink(); sync(); });
readLink();
sync();
