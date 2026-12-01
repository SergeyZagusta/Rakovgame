"""Нарезка арта в тайлы игры.

Исходники в репозиторий не входят (большие PNG). Положите их в art-src/:
  art-src/tiles.png    лист 6×4 гекса с плоским верхом в таком порядке:
                       Раков, Менск, 4 большака / 5 пущ, поле / 4 поля, 2 Ислочи /
                       3 Ислочи, 3 болота
  art-src/hero.png, art-src/gpu.png, art-src/kop.png, art-src/band.png,
  art-src/wolves.png   фигурки на прозрачном фоне

Запуск:  pip install pillow numpy && python tools/cut_art.py
Результат пишется в tiles/.
"""
import pathlib
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / 'art-src', ROOT / 'tiles'
NAMES = [['start', 'end', 'road1', 'road2', 'road3', 'road4'],
         ['forest1', 'forest2', 'forest3', 'forest4', 'forest5', 'field1'],
         ['field2', 'field3', 'field4', 'field5', 'river1', 'river2'],
         ['river3', 'river4', 'river5', 'swamp1', 'swamp2', 'swamp3']]
FIGURES = {'hero': ('hero', 130), 'gpu': ('boss_gpu', 150), 'kop': ('boss_kop', 150),
           'band': ('boss_band', 150), 'wolves': ('boss_wolves', 150)}


def runs(profile, threshold=3):
    """Отрезки, где непрозрачных пикселей больше порога."""
    out, start = [], None
    for i, v in enumerate(profile):
        if v > threshold and start is None:
            start = i
        if v <= threshold and start is not None:
            out.append((start, i - 1)); start = None
    if start is not None:
        out.append((start, len(profile) - 1))
    return [r for r in out if r[1] - r[0] > 50]


def cut_tiles():
    im = Image.open(SRC / 'tiles.png').convert('RGBA')
    a = np.asarray(im)
    mask = (a[:, :, 3] > 128) & (a[:, :, :3].min(2) < 235)
    cols, rows = runs(mask.sum(0)), runs(mask.sum(1))
    assert len(cols) == 6 and len(rows) == 4, (cols, rows)
    for ri, (y0, y1) in enumerate(rows):
        for ci, (x0, x1) in enumerate(cols):
            t = im.crop((x0, y0, x1 + 1, y1 + 1)).resize((240, 208), Image.LANCZOS)
            bg = Image.new('RGB', t.size, (60, 48, 30))
            bg.paste(t, mask=t.split()[3])
            bg.save(OUT / f'{NAMES[ri][ci]}.avif', quality=50)


def cut_figures():
    for src, (dst, width) in FIGURES.items():
        path = SRC / f'{src}.png'
        if not path.exists():
            continue
        im = Image.open(path).convert('RGBA')
        ys, xs = np.where(np.asarray(im)[:, :, 3] > 20)
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        im = im.resize((width, round(width * im.height / im.width)), Image.LANCZOS)
        im.save(OUT / f'{dst}.webp', quality=82, method=6)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    cut_tiles()
    cut_figures()
    print('готово:', OUT)
