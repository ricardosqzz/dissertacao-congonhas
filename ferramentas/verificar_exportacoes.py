"""Não publicar artefatos que contenham apenas outro formato de saída."""
from pathlib import Path
import re
import zipfile
from lxml import etree as ET
root=Path(__file__).resolve().parents[1]
for folder,name in [(root,'Dissertacao_Congonhas'),(root/'artigo','Artigo_CMAS_Congonhas')]:
    html=folder/'_book/html/index.html';word=folder/f'_book/word/{name}.docx'
    assert html.is_file() and html.stat().st_size>1000,html
    assert '<html' in html.read_text(encoding='utf8'),html
    with zipfile.ZipFile(word) as f:
        body=ET.fromstring(f.read('word/document.xml'))
        visible=''.join(body.itertext())
        assert not re.search(r'\?@|@(?:tbl|fig|sec)-|Erro! Fonte de referência|Error! Reference source',visible), 'Remissão não resolvida'
        if folder.name=='artigo':
            assert body.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}lnNumType'),'Artigo sem numeração de linhas'
            figures={f for p in (folder/'secoes').glob('*.qmd') for f in re.findall(r'\(\.\./figuras/([^()]+\.(?:svg|png))\)\{#fig-',p.read_text('utf8'))}
            embedded=body.findall('.//{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip')
            assert len(embedded)>=len(figures)>=5, (len(embedded),figures)
            assert all((folder/'_book/html/figuras'/f).exists() for f in figures),figures
        else:
            for chapter in (root/'capitulos').glob('*.qmd'):
                figures=re.findall(r'\(\.\./figuras-dissertacao/([^()]+\.(?:svg|png))\)\{#fig-',chapter.read_text('utf8'))
                if not figures:
                    continue
                output=(folder/'_book/html/capitulos'/chapter.with_suffix('.html').name).read_text('utf8')
                for figure in figures:
                    assert f'figuras-dissertacao/{figure}' in output and (folder/'_book/html/figuras-dissertacao'/figure).is_file(),figure
            expected=sum(len(re.findall(r'\{#fig-',p.read_text('utf8'))) for p in (root/'capitulos').glob('*.qmd'))
            embedded=body.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}drawing')
            assert len(embedded)>=expected,f'Word com {len(embedded)} de {expected} figuras'
            svgs=sum(len(re.findall(r'\.svg\)\{#fig-',p.read_text('utf8'))) for p in (root/'capitulos').glob('*.qmd'))
            assert len(body.findall('.//{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip'))>=svgs, 'Figura vetorial ausente'
            ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            centered=body.xpath('//w:p[.//w:drawing]/w:pPr/w:jc/@w:val',namespaces=ns)
            assert len(centered)>=expected and set(centered)=={'center'},'Figuras desalinhadas no Word'
    print(name+': HTML e Word presentes e verificados')
