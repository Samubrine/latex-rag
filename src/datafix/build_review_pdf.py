"""Render the fixed references (status fixed_pending_review) into one review PDF.
Every page of every fixed reference is shown (two per review page, 110 dpi), with the
instruction and the fix applied, so nothing beyond page 2 is hidden.
usage: python3 src/datafix/build_review_pdf.py -> notes/test-set-verification/review_fixed_references.pdf"""
import json, os, subprocess, tempfile, shutil, textwrap
from PIL import Image, ImageDraw, ImageFont
items = [json.loads(l) for l in open('data/texpert/references_fixed_bib_v1.jsonl')] + [json.loads(l) for l in open('data/texpert/references_fixed_aux_v1.jsonl')]
items = [o for o in items if o['status'] == 'fixed_pending_review']
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
font = ImageFont.truetype(F + '.ttf', 24); bold = ImageFont.truetype(F + '-Bold.ttf', 28)
out = []
for n, o in enumerate(items, 1):
    d = tempfile.mkdtemp(); open(f'{d}/t.tex', 'w').write(o['reference_code_fixed'])
    for _ in range(2): subprocess.run(['pdflatex', '-interaction=nonstopmode', 't.tex'], cwd=d, capture_output=True, timeout=120)
    subprocess.run(['pdftoppm', '-png', '-r', '110', f'{d}/t.pdf', f'{d}/p'], capture_output=True)
    imgs = [Image.open(f'{d}/{f}').convert('RGB') for f in sorted(os.listdir(d)) if f.startswith('p') and f.endswith('.png')]
    for k in range(0, len(imgs), 2):
        pair = imgs[k:k + 2]; W = 60 + sum(i.width for i in pair) + 30 * (len(pair) - 1)
        W = max(W, 1900)
        head = f'#{n}  {o["texpert_id"]}   pages {k + 1}-{k + len(pair)} of {len(imgs)}'
        body = textwrap.wrap('Instruction: ' + o['instruction'], 130) + textwrap.wrap('Fix: ' + o['action'], 130) if k == 0 else []
        top = 70 + 32 * len(body)
        pg = Image.new('RGB', (W, top + max(i.height for i in pair) + 30), 'white'); dr = ImageDraw.Draw(pg)
        dr.text((30, 20), head, font=bold, fill='black'); y = 64
        for line in body: dr.text((30, y), line, font=font, fill=(40, 40, 40)); y += 32
        x = 30
        for im in pair:
            pg.paste(im, (x, top)); dr.rectangle([x, top, x + im.width, top + im.height], outline=(150, 150, 150)); x += im.width + 30
        out.append(pg)
    shutil.rmtree(d, ignore_errors=True)
os.makedirs('notes/test-set-verification', exist_ok=True)
out[0].save('notes/test-set-verification/review_fixed_references.pdf', save_all=True, append_images=out[1:])
print(len(items), 'references,', len(out), 'review pages')
