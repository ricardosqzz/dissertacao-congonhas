"""Consultas por título com paginação, registro de erros e preservação dos retornos originais."""
# Entrada em plano.json na pasta do script. --destino deve indicar uma pasta nova para a coleta.
# Saída local em JSON por página e diario.jsonl com expressão, horário, total, resposta e URL.
from pathlib import Path
import argparse,datetime,json,time,hashlib,urllib.parse as up,urllib.request as ur
ap=argparse.ArgumentParser()
ap.add_argument('--destino',type=Path,required=True)
ap.add_argument('--bases',default='OpenAlex,EuropePMC')
ap.add_argument('--extensao',action='store_true')
args=ap.parse_args()
spec=json.loads(Path(__file__).with_name('extensao.json' if args.extensao else 'plano.json').read_text('utf8'))
d=args.destino
d.mkdir(parents=True,exist_ok=False)
de,ate=spec['janela']
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def log(z):
 with (d/'diario.jsonl').open('a',encoding='utf8')as f:f.write(json.dumps(z,ensure_ascii=False)+'\n')
 print(z['id'],z['pagina'],z.get('total'),z['estado'],flush=True)
for key,tema,exp in spec['consultas']:
 for b in args.bases.split(','):
    page=1
    cursor='*'
    received=0
    while True:
        if b=='OpenAlex':
            query=('title_and_abstract.search:' if key=='B08' else 'title.search:')+exp+',from_publication_date:'+de+',to_publication_date:'+ate
            url='https://api.openalex.org/works?'+up.urlencode({'filter':query,'per_page':100,'page':page,'select':'id,doi,title,publication_year,publication_date,type,authorships,primary_location,open_access,abstract_inverted_index,language,is_retracted,ids'})
        elif b=='EuropePMC':
            query=('TITLE_ABS' if key=='B08' else 'TITLE')+f':({exp}) AND FIRST_PDATE:[{de} TO {ate}]'
            url='https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+up.urlencode({'query':query,'format':'json','resultType':'core','pageSize':100,'cursorMark':cursor})
        else:raise ValueError(b)
        item={'id':key+'-'+b,'base':b,'tema':tema,'pagina':page,'expressao':query,'endereco':url,'inicio':now()}
        try:
            r=ur.urlopen(ur.Request(url,headers={'User-Agent':'LiteratureReview/Congonhas (bibliographic research)'}),timeout=24)
            data=r.read()
            j=json.loads(data)
            if b=='OpenAlex':
                total,linhas=j['meta']['count'],j['results']
            else:
                total,linhas=j['hitCount'],j['resultList']['result']
                cursor=j.get('nextCursorMark')
            filename=item['id']+'-'+str(page)+'.json'
            (d/filename).write_bytes(data)
            received+=len(linhas)
            item.update(total=total,recebidos=len(linhas),arquivo=filename,sha256=hashlib.sha256(data).hexdigest(),estado='OK',fim=now())
            log(item)
            if received>=total or not linhas:break
            page+=1
        except Exception as error:
            msg=str(error)
            if hasattr(error,'read'):msg+=' '+error.read()[:160].decode('utf8',errors='ignore')
            item.update(estado=msg[:240],fim=now())
            log(item)
            break
        time.sleep(.5)
    time.sleep(.4)
