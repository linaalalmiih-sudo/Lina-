"""Convertit une police (woff2/ttf) en police 3D three.js (format typeface JSON) pour TextGeometry."""
import json, sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

src, out = sys.argv[1], sys.argv[2]
f = TTFont(src)
if 'fvar' in f and len(sys.argv) > 3:  # police variable : on fige la graisse demandée
    from fontTools.varLib import instancer
    f = instancer.instantiateVariableFont(f, {'wght': int(sys.argv[3])})
gs = f.getGlyphSet(); cmap = f.getBestCmap(); upm = f['head'].unitsPerEm
chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzàâäçéèêëîïôöùûüÀÂÉÈÊÎÔÙÛÇœ0123456789 .,:;!?'’-–%*°&()/+«»\"#@"
glyphs = {}
for ch in chars:
    cp = ord(ch)
    if cp not in cmap: continue
    name = cmap[cp]; pen = DecomposingRecordingPen(gs); gs[name].draw(pen)
    o = []; cur = None
    for op, pts in pen.value:
        if op == 'moveTo':
            (x, y), = pts; o += ['m', round(x), round(y)]; cur = (x, y)
        elif op == 'lineTo':
            (x, y), = pts; o += ['l', round(x), round(y)]; cur = (x, y)
        elif op == 'qCurveTo':
            # suite de contrôles implicites (TrueType) → quadratiques simples
            *ctrls, end = pts
            if end is None: continue
            for i, c in enumerate(ctrls):
                e = end if i == len(ctrls) - 1 else ((c[0] + ctrls[i + 1][0]) / 2, (c[1] + ctrls[i + 1][1]) / 2)
                o += ['q', round(e[0]), round(e[1]), round(c[0]), round(c[1])]
            cur = end
        elif op == 'curveTo':
            c1, c2, e = pts; o += ['b', round(e[0]), round(e[1]), round(c1[0]), round(c1[1]), round(c2[0]), round(c2[1])]; cur = e
        elif op in ('closePath', 'endPath'):
            pass
    glyphs[ch] = {'ha': gs[name].width, 'x_min': 0, 'x_max': gs[name].width, 'o': ' '.join(map(str, o))}
hhea = f['hhea']
data = {'glyphs': glyphs, 'familyName': f['name'].getDebugName(1), 'ascender': hhea.ascent, 'descender': hhea.descent,
        'underlinePosition': -100, 'underlineThickness': 50, 'boundingBox': {'yMin': hhea.descent, 'xMin': 0, 'yMax': hhea.ascent, 'xMax': upm},
        'resolution': upm, 'original_font_information': {'format': 0, 'fontFamily': f['name'].getDebugName(1)}}
json.dump(data, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(out, len(glyphs), 'glyphes')
