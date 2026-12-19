"""Ajustes editoriais portáveis; não altera o texto nem rasteriza figuras."""
import sys,zipfile,tempfile,os,re
from pathlib import Path
from lxml import etree as ET

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ET.register_namespace('w',W)
def q(s):return '{'+W+'}'+s
def child(parent,name):
    node=parent.find(q(name))
    if node is None:
        node=ET.Element(q(name))
        if name in {'pPr','rPr','tblPr','tcPr','trPr'}:parent.insert(0,node)
        else:parent.append(node)
    return node

def paragraph(txt,size=12,space=0,bold=False,align='center',new=False,indent=0):
    p=ET.Element(q('p'))
    pr=child(p,'pPr')
    if new:child(pr,'pageBreakBefore')
    sp=child(pr,'spacing')
    for k,v in [('before',space*20),('after',80),('line',280),('lineRule','auto')]:sp.set(q(k),str(v))
    if indent:child(pr,'ind').set(q('left'),str(indent))
    child(pr,'jc').set(q('val'),align)
    r=child(p,'r')
    f=child(r,'rPr')
    font=child(f,'rFonts')
    for a in ('ascii','hAnsi','cs'):font.set(q(a),'Arial')
    if bold:child(f,'b')
    child(f,'color').set(q('val'),'000000')
    child(f,'sz').set(q('val'),str(2*size))
    child(r,'t').text=txt
    return p

def front(root):
    body=root.find(q('body'))
    def text(p):return ''.join(x.text or '' for x in p.iter(q('t'))).strip()
    if not any(text(el)=='Resumo' for el in list(body)[:7]):return
    toc=body.find(q('sdt'))
    intro=next(el for el in body if text(el).startswith('1. Introdução'))
    title,author=body[0],body[1]
    subject,student=text(title),text(author)
    program='Programa de Pós-Graduação em Saneamento, Meio Ambiente e Recursos Hídricos'
    cover=[paragraph('UNIVERSIDADE FEDERAL DE MINAS GERAIS',bold=True),paragraph('Escola de Engenharia'),
           paragraph(program),paragraph(student,space=89),paragraph(subject.upper(),14,94,True),
           paragraph('Belo Horizonte',space=174),paragraph('2026')]
    cover.extend([paragraph(student,new=True),paragraph(subject.upper(),14,106,True),
                  paragraph('Dissertação apresentada ao '+program+' da Universidade Federal de Minas Gerais, como requisito parcial à obtenção do título de Mestre em Saneamento, Meio Ambiente e Recursos Hídricos.',11,64,align='both',indent=4040),
                  paragraph('Área de concentração em Meio Ambiente',11,9,align='left',indent=4040),
                  paragraph('Linha de pesquisa em Caracterização, prevenção e controle da poluição',11,8,align='left',indent=4040),
                  paragraph('Orientadora Prof.ª Taciana Toledo de Almeida Albuquerque',11,8,align='left',indent=4040),
                  paragraph('Belo Horizonte',space=89),paragraph('2026')])
    body.remove(author);body.remove(title)
    for pos,p in enumerate(cover):body.insert(pos,p)
    if toc is not None:body.remove(toc)
    for el in body.findall(q('p')):
        if text(el)=='Abstract': child(child(el,'pPr'),'pageBreakBefore')
    marker=intro.getprevious()
    if marker is None or marker.tag!=q('bookmarkStart'):marker=intro
    items={'Figura':[],'Tabela':[]}
    idx=max([int(x.get(q('id'))) for x in root.iter(q('bookmarkStart'))]+[0])
    for p in body.iter(q('p')):
        style=p.find(q('pPr')+'/'+q('pStyle'))
        if style is None or style.get(q('val'))!='ImageCaption':continue
        m=re.match(r'^(Figura|Tabela)\s+((?:\d+|[A-Z])(?:\.\d+)*):\s*(.+)',text(p))
        if not m:continue
        key,number,caption=m.groups()
        idx+=1
        name=f'item_{idx}'
        start=ET.Element(q('bookmarkStart'),{q('id'):str(idx),q('name'):name})
        p.insert(1,start);p.append(ET.Element(q('bookmarkEnd'),{q('id'):str(idx)}))
        short=re.split(r'\.\s+(?=[A-ZÉÓÍ])',caption)[0].rstrip('.')
        row=paragraph(f'{number}   {short}',10,2,align='left')
        prop=row.find(q('pPr'))
        tabs=ET.Element(q('tabs'));prop.insert(0,tabs)
        ET.SubElement(tabs,q('tab'),{q('val'):'right',q('leader'):'dot',q('pos'):'8980'})
        child(prop,'keepLines')
        run=row.find(q('r'));row.remove(run)
        ET.SubElement(row,q('hyperlink'),{q('anchor'):name}).append(run)
        ET.SubElement(ET.SubElement(row,q('r')),q('tab'))
        ET.SubElement(row,q('fldSimple'),{q('instr'):f' PAGEREF {name} \\h '})
        items[key].append(row)
    def insert(p):body.insert(body.index(marker),p)
    for typ,rows in items.items():
        if rows:
            insert(paragraph('LISTA DE '+typ.upper()+'S',14,0,True,new=True))
            for row in rows:insert(row)
    insert(paragraph('LISTA DE ABREVIATURAS E SIGLAS',14,0,True,new=True))
    for term in [
        'ABC    Ordenação por participação acumulada em três classes',
        'AERMET    Processador meteorológico do sistema AERMOD',
        'AERMOD    Modelo de dispersão do comitê de modelagem da AMS e da EPA',
        'AMS    American Meteorological Society',
        'Conama    Conselho Nacional do Meio Ambiente',
        'EPA    Environmental Protection Agency',
        'IBGE    Instituto Brasileiro de Geografia e Estatística',
        'IC    Intervalo de confiança',
        'MAE    Erro absoluto médio',
        'MMA    Ministério do Meio Ambiente e Mudança do Clima',
        'MP    Material particulado',
        'OMS    Organização Mundial da Saúde',
        'P98    Percentil 98',
        'PF    Padrão final',
        'PI    Padrão intermediário',
        'RMSE    Raiz do erro quadrático médio',
        'RR    Risco relativo',
        'SIM    Sistema de Informações sobre Mortalidade',
        'SIRGAS    Sistema de Referência Geocêntrico para as Américas',
        'UTC    Tempo Universal Coordenado',
        'UTM    Projeção Universal Transversa de Mercator',
        'WRF    Weather Research and Forecasting']:
        insert(paragraph(term,11,3,align='left'))
    if toc is not None:
        child(child(next(toc.iter(q('p'))),'pPr'),'pageBreakBefore')
        insert(toc)

def run(path):
    path=Path(path)
    with zipfile.ZipFile(path) as archive:files={n:archive.read(n) for n in archive.namelist()}
    root=ET.fromstring(files['word/document.xml'])
    # Cabeçalhos das tabelas repetidos; dimensões preservadas no modelo.
    for table in root.iter(q('tbl')):
        if len(table.findall(q('tr')))==1 and table.find('.//'+q('pStyle')+'[@'+q('val')+'="ImageCaption"]') is not None:
            continue
        rows=table.findall(q('tr'))
        if rows:child(child(rows[0],'trPr'),'tblHeader')
        for row_index,row in enumerate(rows):
            child(child(row,'trPr'),'cantSplit')
            if len(rows)<=12 and row_index<len(rows)-1:
                for paragraph in row.iter(q('p')):
                    pr=child(paragraph,'pPr');keep=child(pr,'keepNext');pr.remove(keep);pr.insert(1 if pr.find(q('pStyle')) is not None else 0,keep)
        for paragraph in table.iter(q('p')):
            pr=child(paragraph,'pPr');child(pr,'jc').set(q('val'),'left')
            spacing=child(pr,'spacing');spacing.set(q('line'),'240');spacing.set(q('lineRule'),'auto');spacing.set(q('before'),'0');spacing.set(q('after'),'60')
        for r in table.iter(q('r')):
            pr=child(r,'rPr');child(pr,'sz').set(q('val'),'20')
        if rows:
            for r in rows[0].iter(q('r')):child(child(r,'rPr'),'b')
        grid=table.find(q('tblGrid'))
        if grid is not None and len(grid)==6:
            widths=[1361,1451,1814,1542,1179,1724]
            for col,width in zip(grid,widths):col.set(q('w'),str(width))
            for row in rows:
                cells=row.findall(q('tc'))
                if len(cells)==6:
                    for cell,width in zip(cells,widths):
                        size=child(child(cell,'tcPr'),'tcW');size.set(q('w'),str(width));size.set(q('type'),'dxa')
    for p in root.iter(q('p')):
        pr=p.find(q('pPr'));style=pr.find(q('pStyle')) if pr is not None else None
        if style is not None and style.get(q('val'),'').startswith(('Heading','Ttulo1','Ttulo2','Ttulo3','Ttulo4')):
            if style.get(q('val')) in {'Heading1','Ttulo1'} and '--artigo' not in sys.argv:
                child(pr,'pageBreakBefore')
            child(pr,'keepLines')
            child(pr,'keepNext')
        label=''.join(z.text or '' for z in p.iter(q('t')))
        has_image = p.find('.//'+q('drawing')) is not None
        is_figure_caption = style is not None and style.get(q('val')) in {'ImageCaption','Caption'}
        if has_image or (not is_figure_caption and re.match(r'^(?:Tabela|Quadro|Figura|Table|Figure)\s+\d+\b',label)):
            pr=child(p,'pPr');keep=child(pr,'keepNext');pr.remove(keep);pr.insert(1 if pr.find(q('pStyle')) is not None else 0,keep)
        if has_image:
            spacing=child(pr,'spacing');spacing.set(q('before'),'140');spacing.set(q('after'),'100')
            child(pr,'jc').set(q('val'),'center')
        if is_figure_caption and not has_image:
            child(pr,'keepLines')
            if label.startswith(('Table','Tabela')):child(pr,'keepNext')
            spacing=child(pr,'spacing');spacing.set(q('line'),'250');spacing.set(q('lineRule'),'auto');spacing.set(q('before'),'0');spacing.set(q('after'),'130')
            for r in p.iter(q('r')):child(child(r,'rPr'),'sz').set(q('val'),'20')
    if '--artigo' not in sys.argv:
        for node in root.iter(q('t')):
            if node.text and re.match(r'^Appendix [ABC] ',node.text):
                node.text=node.text.replace('Appendix ','Apêndice ',1).replace(' — ',' – ',1)
        for pg in root.iter(q('p')):
            if re.match(r'^(C\.\d+\s+)?Vento de (norte|nordeste|leste|sudeste|sul|sudoeste|oeste|noroeste)$',''.join(v.text or '' for v in pg.iter(q('t'))).strip()):
                child(child(pg,'pPr'),'pageBreakBefore')
        front(root)
        for sec in root.iter(q('sectPr')):
            if sec.find(q('titlePg')) is None:
                title=ET.Element(q('titlePg'))
                next_item=next((e for e in sec if e.tag in [q('textDirection'),q('docGrid'),q('printerSettings')]),None)
                if next_item is None:sec.append(title)
                else:sec.insert(sec.index(next_item),title)
    if '--artigo' in sys.argv:
        # Ordem de autoria usual no manuscrito: título, autores e afiliações.
        body=root.find(q('body'))
        def style_of(p):
            pr=p.find(q('pPr'));st=pr.find(q('pStyle')) if pr is not None else None
            return st.get(q('val')) if st is not None else ''
        top=list(body)[:10]
        subtitle=next((p for p in top if style_of(p)=='Subtitle'),None)
        author=next((p for p in top if style_of(p)=='Author'),None)
        if subtitle is not None and author is not None:
            body.remove(subtitle);body.insert(body.index(author)+1,subtitle)
        for sec in root.iter(q('sectPr')):
            old=sec.find(q('lnNumType'))
            if old is not None:sec.remove(old)
            line=ET.Element(q('lnNumType'))
            for key,value in [('countBy','1'),('start','1'),('restart','continuous'),('distance','150')]:line.set(q(key),value)
            following=next((n for n in sec if n.tag in [q('pgNumType'),q('cols'),q('formProt'),q('vAlign')]),None)
            if following is not None:sec.insert(sec.index(following),line)
            else:sec.append(line)
    files['word/document.xml']=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    settings=ET.fromstring(files['word/settings.xml']);child(settings,'updateFields').set(q('val'),'true')
    files['word/settings.xml']=ET.tostring(settings,encoding='utf-8',xml_declaration=True)
    fd,tmp=tempfile.mkstemp(suffix='.docx',dir=path.parent);os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as archive:
            for name,data in files.items():archive.writestr(name,data)
        os.replace(tmp,path)
    finally:
        if Path(tmp).exists():Path(tmp).unlink()
    print('Word preparado:',path)

if __name__=='__main__':run(sys.argv[1])
