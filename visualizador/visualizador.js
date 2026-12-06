
"use strict";
const D = window.CONGONHAS_DATA;
const results = window.CONGONHAS_RESULTS;
const NS = "http://www.w3.org/2000/svg";
const dirs = ["N","NE","L","SE","S","SO","O","NO"];
const names = ["Norte","Nordeste","Leste","Sudeste","Sul","Sudoeste","Oeste","Noroeste"];
const colors = ["#BBDDE5","#77B8C3","#318EAA","#075A7A","#D59838","#B14739"];
const $ = id => document.getElementById(id);
const modes = {direcional:"Por vento", geral:"Meteorologia completa", sintese:"Síntese e testes", saude:"Avaliação sanitária"};
const periodNames = {"1h":"Máximo de 1 h","24h":"Máximo de 24 h",anual:"Média anual trienal",conjunto:"Indicadores conjuntos",resumo:"Resumo"};
const keys = ["mode","period","product","direction"];
const defaults = {mode:"geral",period:"anual",product:"Regioes_gestao",direction:"N"};
const state = {...defaults, zoom:100};

function readLink() {
  const hash = new URLSearchParams(location.hash.slice(1));
  for (const key of keys) state[key] = hash.get(key) || defaults[key];
}
function node(tag,attrs={},text){const el=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))el.setAttribute(k,v);if(text!==undefined)el.textContent=text;return el}
function xy(a,r){return [160+Math.sin(a*Math.PI/180)*r,160-Math.cos(a*Math.PI/180)*r]}
function wedge(a,b,r0,r1){const p=xy(a,r1),q=xy(b,r1),s=xy(b,r0),t=xy(a,r0);return `M ${p} A ${r1} ${r1} 0 0 1 ${q} L ${s} A ${r0||.001} ${r0||.001} 0 0 0 ${t} Z`}
function selectDirection(i){state.mode='direcional';state.direction=dirs[i];if(state.period==='anual'||state.period==='conjunto'||state.period==='resumo')state.period='24h';sync()}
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

function buttons(id, values, caption) {
  const target = $(id);
  const nodes = values.map(value => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "button";
    button.dataset.value = value;
    button.textContent = caption(value);
    button.setAttribute("aria-pressed",String(state[id] === value));
    button.addEventListener("click", () => {
      if (id === "mode" && value === "saude") state.period = "anual";
      if (id === "mode" && value === "geral" && state.period === "resumo") state.period = "anual";
      state[id] = value;
      sync();
    });
    return button;
  });
  target.replaceChildren(...nodes);
}

const healthProducts = {anual:{"Metas":"Metas anuais e fração evitável"}, "24h":{"Metas_diarias":"Metas diárias por estação"}, resumo:{"SIM":"Mortalidade de residentes"}, serie:{"GLM":"Partículas e mortalidade diária"}};
const managementCaption = "Classificação zonal com ocupação observada, uso previsto e contribuição dos grupos. A prioridade receptora prevalece na cor quando coincide com controle de fontes. O anual é a referência territorial.";

function sync() {
  const focus = document.activeElement;
  const buttonGroup = focus?.dataset.value && focus.parentElement.id;
  const buttonValue = focus?.dataset.value;
  const focusedDirection = focus?.dataset.direction;
  if (!Object.hasOwn(modes,state.mode)) state.mode = defaults.mode;
  if (!dirs.includes(state.direction)) state.direction = "N";
  const health = state.mode === "saude";
  const rows = D.catalog.filter(x => x.mode === state.mode);
  const periods = health ? Object.keys(healthProducts) : [...new Set(rows.map(x => x.period))];
  if (!periods.includes(state.period)) state.period = periods[0];
  const available = rows.filter(x => x.period === state.period);
  const products = health ? Object.keys(healthProducts[state.period]) : [...new Set(available.map(x => x.product))];
  if (!products.includes(state.product)) state.product = products[0];
  buttons("mode",Object.keys(modes),value => modes[value]);
  buttons("period",periods,value => health ? ({anual:"Longo prazo", "24h":"Dias válidos", resumo:"Resumo do SIM", serie:"Série temporal"}[value]) : (periodNames[value] || value));
  buttons("product",products,health ? value => healthProducts[state.period][value] : label);
  const entry = available.find(x => x.product === state.product && (state.mode !== "direcional" || x.direction === state.direction));
  render(entry,health);
  $("wind").hidden = !["direcional","geral"].includes(state.mode);
  if (!$("wind").hidden) renderWind();
  if (buttonGroup) {
    [...$(buttonGroup).children].find(b => b.dataset.value === buttonValue)?.focus({preventScroll:true});
  } else if (focusedDirection) {
    $("rose").querySelector(`[data-direction="${focusedDirection}"]`)?.focus({preventScroll:true});
  }
  const params = new URLSearchParams(Object.fromEntries(keys.map(key => [key,state[key]])));
  try { history.replaceState(null,"","#"+params); } catch {}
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
  const rows = results.roles.map(role => [role,...Object.keys(pollutants).map(p => format(data[p].roles[role] || 0))]);
  el.append(make("h3","Zonas por papel principal"),table(["Papel","MP₁₀","MP₂,₅"],rows));
  const stats = Object.keys(pollutants).map(p => {
    const m = data[p];
    return [pollutants[p],format(m.changed),format(m.overlap),format(m.min_agreement,1)+"%"];
  });
  el.append(table(["Poluente","Mudanças de papel","Com ambos os papéis","Concordância mínima"],stats));
  el.append(make("p","As mudanças são medidas em relação à classe predominante na regra anterior. A concordância compara os cortes alternativos com o caso de referência.",{class:"meta"}));
  el.append(files([
    ["Zonas e atributos (CSV)","classificacao_zonas.csv"],["Áreas e população por uso (CSV)","resumo_por_uso.csv"],
    ["Transições (CSV)","transicoes.csv"],["Sensibilidade dos cortes (CSV)","sensibilidade.csv"],["Contribuições ABC (CSV)","ABC_receptores_protegidos.csv"],
  ]));
}

function healthDetails() {
  const el = $("results");
  if (state.period === "anual") {
    el.append(make("p","Rede elegível de 2023 a 2025. A quantidade de zonas indica onde a média atribuída teria redução ao aplicar cada meta. As frações máximas de MP₂,₅ são estimativas condicionais de cenário.",{class:"meta"}));
    const rows = results.annual.map(({pollutant,stage,standard,observed,reduction,fraction}) =>
      [pollutants[pollutant]+" · "+stage,format(standard,1),format(observed),format(reduction),format(fraction,2)]);
    el.append(table(["Poluente e etapa","Meta (µg/m³)","Zonas observadas","Com redução","Fração máx. (%)"],rows));
    el.append(files([["Resumo anual (CSV)","resumo_anual.csv"],["Padrões de referência (CSV)","referencias_conama_506.csv"],["Protocolo DATASUS","Protocolo_DATASUS.md"]]));
  } else if (state.period === "24h") {
    el.append(make("p","Cada linha soma dias-estação acima da meta de 24 h. Um mesmo dia pode aparecer em várias estações. Cada comparação usa as médias diárias válidas." ,{class:"meta"}));
    el.append(table(["Poluente e etapa","Meta (µg/m³)","Estações","Dias-estação válidos","Dias-estação acima"],results.daily.map(row => [pollutants[row.pollutant]+" · "+row.stage,format(row.standard,1),format(row.stations),format(row.valid),format(row.exceed)])));
    el.append(files([["Cenários por estação (CSV)","cenarios_diarios_estacoes.csv"],["Padrões de referência (CSV)","referencias_conama_506.csv"]]));
  } else if (state.period === "serie") {
    el.append(make("p","Congonhas, 2019–2024. Associação exploratória por aumento de 10 µg/m³ na média observada do dia de ocorrência e do anterior. A regressão considera tendência, sazonalidade, dia da semana, temperatura e umidade.",{class:"meta"}));
    const endpoints = {nao_externas:"Causas não externas",cardiorrespiratorias:"Circulatórias e respiratórias"};
    const rows = results.epidemiology.map(r => [
      pollutants[r.pollutant]+" · "+endpoints[r.endpoint],format(r.days),format(r.events),
      format(r.rr,3),format(r.lo,3)+" a "+format(r.hi,3),
    ]);
    el.append(table(["Poluente e desfecho","Dias","Óbitos","RR","IC 95%"],rows));
    el.append(make("p","Os intervalos incluem RR = 1 em todos os ajustes de referência. O resultado é impreciso para quantificar um efeito municipal ou estimar eventos evitáveis.",{class:"meta"}));
    el.append(make("img",undefined,{src:"dados/RR_mortalidade_particulas.svg",class:"health-chart",
      alt:"Razões de risco e intervalos por poluente e especificação. As estimativas variam e os intervalos cruzam a linha de referência no valor um."}));
    el.append(files([["Modelos e diagnósticos (CSV)","regressao_mortalidade.csv"],
      ["Contagens anuais (CSV)","mortalidade_serie_resumo_anual.csv"],
      ["Figura (SVG)","RR_mortalidade_particulas.svg"],["Método e referências","Metodo_serie_temporal.md"]]));
  } else {
    el.append(make("p","Óbitos não fetais de residentes em Congonhas em 2023, segundo o Sistema de Informações sobre Mortalidade. São contagens basais por idade.",{class:"meta"}));
    el.append(table(["Faixa etária","Óbitos de residentes"],results.mortality.map(([age,total]) => [age,format(total)])));
    el.append(files([["Totais por idade (CSV)","SIM_totais_idade.csv"],["Série mensal (CSV)","SIM_serie_mensal.csv"],["Causas agrupadas (CSV)","SIM_contexto_causas.csv"],["Protocolo DATASUS","Protocolo_DATASUS.md"]]));
  }
}

function render(entry,health) {
  $("status").textContent = "";
  $("figureTitle").textContent = health ? healthProducts[state.period][state.product] : label(state.product);
  $("figureSub").textContent = health ? "Avaliação sanitária · Congonhas" :
    (state.mode === "direcional" ? "Vento de "+names[dirs.indexOf(state.direction)] : modes[state.mode])+" · "+(periodNames[state.period] || state.period);
  const managed = state.mode === "geral" && state.product === "Regioes_gestao";
  const generalNetwork = state.mode === "geral" && state.product === "Cobertura_prioridades";
  $("caption").textContent = managed ? managementCaption : generalNetwork
    ? "Cobertura da rede sobre a mancha do quintil superior. O diagnóstico usa entornos de 4 km das estações elegíveis."
    : D.descriptions[state.product] || "";
  $("caption").hidden = health;
  for (const id of ["canvas","tools"]) $(id).hidden = health || !entry;
  const pane = $("results");
  pane.replaceChildren();
  pane.hidden = !(health || managed);
  if (health) { healthDetails(); return; }
  if (!entry) { $("status").textContent = "Resultado indisponível neste recorte."; return; }
  if ($("map").getAttribute("src") !== entry.src) $("map").src = entry.src;
  $("map").alt = $("figureTitle").textContent+" · "+$("figureSub").textContent;
  $("download").href = entry.src;
  if (managed) management();
}

function renderWind() {
  rose();
  const directional = state.mode === "direcional";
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

function zoom(value) {
  state.zoom = Math.max(75,Math.min(200,value));
  $("zoomValue").textContent = state.zoom+"%";
  $("map").style.width = state.zoom+"%";
}

$("less").onclick = () => zoom(state.zoom-25);
$("more").onclick = () => zoom(state.zoom+25);
$("map").onerror = () => { $("status").textContent = "Imagem não encontrada. Para leitura sem conexão, extraia o pacote completo."; };
["0–0,5","0,5–1","1–2","2–3","3–5","5–10"].forEach((value,i) => {
  const span = make("span"), swatch = make("i",undefined,{class:"swatch"});
  swatch.style.background = colors[i];
  span.append(swatch,document.createTextNode(value));
  $("speeds").append(span);
});
window.addEventListener("hashchange", () => { readLink(); sync(); });
readLink();
sync();
