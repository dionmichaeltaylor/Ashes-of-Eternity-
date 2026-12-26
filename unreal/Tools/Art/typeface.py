"""The game's lettering as one picture and a table: EB Garamond (SIL Open Font Licence, see CREDITS.md), the same as in the first menu.
   python3 typeface.py        Writes SourceArt/UI/T_HUD_Letters.png and Source/AshesOfEternity/UI/AOELetters.inl"""
import os, sys, io, numpy as np, cv2
from fontTools.ttLib import TTFont; from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); f = TTFont(ROOT+'/../crypt/art/body.woff2'); have = set(f.getBestCmap()); f.flavor = None
if 'fvar' in f: from fontTools.varLib.instancer import instantiateVariableFont; print({a.axisTag: (a.minValue, a.maxValue) for a in f['fvar'].axes}); f = instantiateVariableFont(f, {'wght': 500})
b = io.BytesIO(); f.save(b); PX = 60; font = ImageFont.truetype(io.BytesIO(b.getvalue()), PX); want = [c for c in range(32, 127)]+[0x2019, 0x2013, 0x2014, 0xB7, 0xD7, 0xE9]; no = [chr(c) for c in want if c not in have]; print('not in the font:', no); cs = [c for c in want if c in have]
W, pad = 1024, 5; x = y = pad; row = 0; im = Image.new('L', (W, 1024)); d = ImageDraw.Draw(im); asc, desc = font.getmetrics(); T = []
for c in cs:
    l, t, r, bt = font.getbbox(chr(c), anchor='ls'); w, h = r-l, bt-t
    if x+w+pad*2 > W: x = pad; y += row+pad*2; row = 0
    d.text((x-l, y-t), chr(c), font=font, fill=255, anchor='ls'); T.append((c, x, y, w, h, l, t, font.getlength(chr(c)))); x += w+pad*2; row = max(row, h)
H = 512 if y+row+pad <= 512 else 1024; a = np.array(im)[:H]; cv2.imwrite(ROOT+'/SourceArt/UI/T_HUD_Letters.png', np.dstack([np.full_like(a, 255)]*3+[a]))
pairs = [(p, q, font.getlength(p+q)-font.getlength(p)-font.getlength(q)) for p in map(chr, cs) for q in map(chr, cs) if p != ' ' and q != ' ']; pairs = [(p, q, k) for p, q, k in pairs if abs(k) > 1.2]
esc = lambda c: str(ord(c)); open(ROOT+'/Source/AshesOfEternity/UI/AOELetters.inl', 'w').write('// Made by Tools/Art/typeface.py. Do not edit.\n// Letter, place and size in the picture, where it sits against the pen and the line, how far the pen moves.\nstatic constexpr float LetterSize = %d.f, LetterRise = %d.f, LetterSheetWide = %d.f, LetterSheetTall = %d.f;\nstatic constexpr FAOELetter Letters[] = {\n%s\n};\nstatic constexpr FAOEKern Kerns[] = {\n%s\n};\n' % (PX, asc, W, H, '\n'.join('\t{ %d, %d, %d, %d, %d, %d, %d, %.2ff },' % t for t in T), '\n'.join('\t'+' '.join('{ %s, %s, %.1ff },' % (esc(p), esc(q), k) for p, q, k in pairs[i:i+6]) for i in range(0, len(pairs), 6)))); print(len(T), 'letters', H, len(pairs), 'pairs', asc, desc)
