"use strict";

const narrowReading=window.matchMedia("(max-width:820px)");
function fitFilterPanel() {
  document.getElementById("filterPanel").open = !narrowReading.matches;
}
narrowReading.addEventListener("change",fitFilterPanel);
fitFilterPanel();

const objectives = [
  {
    name:"Qualidade do ar", action:"Caracterizar",
    question:"Como o material particulado se distribui em Congonhas?",
    reading:"Comece pelas concentrações. Compare o diagnóstico de atendimento com os padrões espaciais da modelagem e consulte os perfis das estações para avaliar a concordância.",
    entry:["geral","anual","Concentracoes"],
    links:[
      ["Concentrações anuais","geral","anual","Concentracoes"],
      ["Atendimento integrado","epa","resumo","EPA_PM10"],
      ["Perfis nas estações","ajuste","PM10","Perfis_horarios"],
      ["Perfis espaciais conjuntos","geral","conjunto","Conjunto_best_cluster_label"],
    ],
  },
  {
    name:"Emissões e dispersão", action:"Relacionar",
    question:"Como a emissão se relaciona com a concentração e com o vento?",
    reading:"Cruze concentração e densidade de emissão. Consulte os cortes, a associação espacial e os recortes de vento antes de atribuir uma concentração a uma fonte próxima.",
    entry:["geral","anual","Emissao_concentracao"],
    links:[
      ["Emissão × concentração","geral","anual","Emissao_concentracao"],
      ["Cortes de emissão","geral","anual","Limiares"],
      ["Influência do vento","direcional","24h","Concentracoes"],
      ["Alcance da associação","geral","conjunto","Correlogramas"],
    ],
  },
  {
    name:"Fontes e gestão", action:"Priorizar",
    question:"Quais grupos contribuem e onde vale priorizar a gestão?",
    reading:"Identifique as fontes predominantes e passe às regiões de gestão. A prioridade receptora considera concentração e densidade populacional, enquanto o controle de fontes considera a emissão.",
    entry:["geral","anual","Regioes_gestao"],
    links:[
      ["Grupo predominante","geral","anual","Grupo_predominante"],
      ["Regiões de gestão","geral","anual","Regioes_gestao"],
      ["Cobertura da rede","geral","anual","Cobertura_prioridades"],
      ["Curvas ABC","sintese","resumo","PB14_ABC_prioridades_PM25"],
    ],
  },
  {
    name:"Exposição e saúde", action:"Avaliar",
    question:"O que a exposição observada permite estimar sobre saúde?",
    reading:"Use os cenários Conama para avaliar benefícios potenciais segundo riscos publicados. As análises exploratórias seguindo o roteiro de Iara da Silva ficam em painéis independentes para mortalidade e internações.",
    entry:["saude","conama","Andreao"],
    links:[
      ["Andreão por etapa","saude","conama","Andreao"],
      ["Internações · SIH/SUS","saude","sih","SihSerie"],
      ["Mortalidade · SIM","saude","resumo","Exploracao"],
      ["Série temporal","saude","serie","GLM"],
      ["Comparação de modelos","saude","modelos","Ajuste_modelos"],
      ["Guia de leitura","saude","modelos","Guia_modelos"],
    ],
  },
];

const goalThree = new Set(["Regioes_gestao","Cobertura_prioridades","Grupo_predominante",
  "PB9_contribuicoes_HH","Figura_PB11","PB14_ABC_prioridades_PM10","PB14_ABC_prioridades_PM25","Grade_Gestao"]);
const goalTwo = new Set(["Moran_bivariado","Emissao_concentracao","Limiares","Estabilidade_limiares","Correlogramas",
  "Figura_PB3","PB6_correlogramas","PB8_limiares_associativos","Figura_PB10","PB12_cinco_faixas_emissao",
  "PB13_estabilidade_limiares","PB16_frequencia_direcional"]);

function currentObjective() {
  if (state.mode==="saude") return 3;
  if (goalThree.has(state.product)) return 2;
  if (state.mode==="direcional" || state.product.startsWith("Figura_PB15_") || goalTwo.has(state.product)) return 1;
  return 0;
}

function openResult(route) {
  [state.mode,state.period,state.product] = route;
  if(narrowReading.matches) $("filterPanel").open=false;
  sync(true);
}

function renderReading() {
  const index=currentObjective(), goal=objectives[index];
  const focused=document.activeElement?.dataset.route;
  $("objectives").replaceChildren(...objectives.map((item,i)=>{
    const anchor=make("a",undefined,{href:resultHref(item.entry),class:"objective-card","data-route":"objective-"+i});
    if (i===index) anchor.setAttribute("aria-current","step");
    const copy=make("span",undefined,{class:"objective-copy"});
    copy.append(make("span",item.action,{class:"objective-action"}),make("strong",item.name));
    anchor.append(make("span",String(i+1).padStart(2,"0"),{class:"objective-number"}),copy);
    anchor.addEventListener("click",e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault(); openResult(item.entry);
    });
    return anchor;
  }));
  $("filterSummary").textContent=modes[state.mode].replace(/^\d+ · /,"");
  $("objectiveGuide").open = $("objectiveGuide").open && $("objectiveGuide").dataset.objective === String(index);
  $("objectiveGuide").dataset.objective = index;
  $("objectiveQuestion").textContent=goal.question;
  $("objectiveReading").textContent=goal.reading;
  const links=goal.links.filter(([,mode,period]) => mode!==state.mode || period!==state.period).map(([name,...route])=>{
    const item=make("a",name,{href:resultHref(route),class:"reading-link","data-route":"guide-"+route.join("-")});
    item.addEventListener("click",e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      e.preventDefault(); openResult(route);
    });
    return item;
  });
  $("relatedResults").replaceChildren(...links);
  $("relatedResults").hidden = links.length === 0;
  if (focused) [...document.querySelectorAll("[data-route]")].find(e=>e.dataset.route===focused)?.focus({preventScroll:true});
}

function resultHref(route) {
  const [mode,period,product]=route;
  return "#"+new URLSearchParams({mode,period,product,direction:state.direction});
}
