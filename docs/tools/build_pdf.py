"""Build the proposal PDF from PROPOSAL.md (GitHub-flavoured) with working internal links."""
import re, sys, markdown
from markdown.extensions.toc import TocExtension
from playwright.sync_api import sync_playwright

SRC, ROOT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]   # PROPOSAL.md, repo root, output pdf

def gh_slug(text, sep):
    text = re.sub(r'[^\w\- ]', '', text.strip().lower())
    return text.replace(' ', '-')

FORMULA = ('<div class="formula"><i>n</i><sub>min</sub> = &lceil; <span class="frac"><span class="num">'
           '<i>&lambda;&#770;</i><sub>p90</sub>(<i>t</i> + <i>h</i>)</span><span class="den"><i>&mu;</i>'
           '<sub>SLO</sub> &middot; <i>u</i></span></span> &rceil;</div>')
INLINE = {r'$\hat{\lambda}$': '<i>&lambda;&#770;</i>', r'$\mu$': '<i>&mu;</i>', r'$u$': '<i>u</i>'}

md = open(SRC, encoding='utf-8').read()
md = re.sub(r'\$\$.*?\$\$', '@@FORMULA@@', md, flags=re.S)
for k, v in INLINE.items():
    md = md.replace(k, v)
body = markdown.markdown(md, extensions=['tables', TocExtension(slugify=gh_slug)])
body = body.replace('<p>@@FORMULA@@</p>', FORMULA)
body = re.sub(r'<strong>(\[TO FILL[^<]*\])</strong>', r'<mark>\1</mark>', body)
body = re.sub(r'<td>(\d{1,2} (?:Dec|Jan)(?: 20\d\d)?)</td>', r'<td class="nw">\1</td>', body)

css = open('style.css', encoding='utf-8').read()
html = f'<!DOCTYPE html><html><head><meta charset="utf-8"><base href="file://{ROOT}/"><style>{css}</style></head><body>{body}</body></html>'
open('/tmp/proposal_build.html', 'w', encoding='utf-8').write(html)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg = b.new_page()
    pg.goto('file:///tmp/proposal_build.html'); pg.wait_for_timeout(500)
    pg.pdf(path=OUT, format='A4', print_background=True, display_header_footer=True,
           header_template='<span></span>',
           footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#888">SLOScale proposal · page <span class="pageNumber"></span> of <span class="totalPages"></span></div>',
           margin={'top': '16mm', 'bottom': '16mm', 'left': '16mm', 'right': '16mm'})
    b.close()
