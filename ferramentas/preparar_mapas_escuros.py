"""Gera pranchas escuras para a tela a partir das prévias cartográficas claras."""
from pathlib import Path

import numpy as np
from PIL import Image

MAPS = {
    "Concentracoes", "Quintis", "Quintis_referencia_comum", "Moran_local", "Moran_bivariado",
    "Emissao_concentracao", "Regioes_gestao", "Cobertura_prioridades", "Grupo_predominante",
    "Conjunto_best_cluster_label", "Conjunto_ward4_label",
    *(f"Figura_PB{i}" for i in (1,2,3,4,5,10,11)),
}

# Branco do papel, fundo neutro, cinzas e traços
GRAY = [0,45,75,115,160,195,220,235,248,255]
DARK = np.array([
    [234,241,238], [194,211,205], [153,176,168], [114,137,130], [130,151,142],
    [105,125,116], [69,88,81], [49,65,60], [34,47,43], [24,35,32],
], dtype=np.float32)


def recolor(img):
    rgb=np.asarray(img.convert("RGB"),dtype=np.float32)
    gray=rgb.mean(axis=-1)
    chroma=np.ptp(rgb,axis=-1)
    greenish=(rgb[...,1]-rgb[...,0]>=5)&(rgb[...,1]-rgb[...,2]>=6)&(gray>185)
    # Tons quentes e quase neutros incluem o fundo e as bordas suavizadas pela compressão.
    threshold=np.where(greenish,11,34)
    weight=np.clip((threshold-chroma)/np.where(greenish,6,17),0,1)
    neutral=weight*weight*(3-2*weight)
    dark=np.stack([np.interp(gray,GRAY,DARK[:,j]) for j in range(3)],axis=-1)
    mixed=rgb+(dark-rgb)*neutral[...,None]
    return Image.fromarray(np.rint(mixed).astype(np.uint8))


def prepare_dark(target, catalog):
    result={}
    for row in catalog:
        if row["product"] not in MAPS and not row["product"].startswith(("Figura_PB15_", "Conama_mapa_", "EPA_")):
            continue
        src=row["src"]
        if src in result:
            continue
        original=Path(target)/src
        themed=Path(target)/"mapas-escuros"/original.name
        themed.parent.mkdir(exist_ok=True)
        with Image.open(original) as img:
            recolor(img).save(themed,format="WEBP",quality=88,method=2)
        result[src]=themed.relative_to(target).as_posix()
    return result

