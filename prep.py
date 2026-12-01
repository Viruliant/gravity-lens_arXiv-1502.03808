#!/usr/bin/env python3
"""Preprocess BHLensRev1.tex so pandoc -> GFM comes out clean:
- figure envs -> includegraphics paragraphs + numbered italic caption
- \cite{keys} -> [n, n, ...] numbered per bibitem order
- \ref{key}  -> plain numbers for sections/figures/equations
- thebibliography -> numbered markdown-friendly enumerate
- indented env -> quote env
"""
import re, sys

src = open(sys.argv[1], encoding='utf-8').read()

def balanced(text, start):
    """start = index of '{' following a command; return (inner, end_index_after_close)."""
    i, depth = start, 0
    while i < len(text):
        c = text[i]
        if c == '\\':
            i += 2; continue
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return text[start+1:i], i+1
        i += 1
    raise ValueError('unbalanced braces at %d' % start)

def find_env(text, name):
    """yield (start, end) spans of \\begin{name}...\\end{name} (outermost, non-nested ok)."""
    pat = re.compile(r'\\begin\{' + name + r'\}(?:\[[^\]]*\])?')
    pos = 0
    while True:
        m = pat.search(text, pos)
        if not m: return
        endtok = '\\end{%s}' % name
        e = text.find(endtok, m.end())
        yield m.start(), e + len(endtok)
        pos = e + len(endtok)

# ---------- bibliography ----------
bibkeys = [mm.group(1) for mm in re.finditer(r'\\bibitem\{([^}]*)\}', src)]
citenum = {k: i+1 for i, k in enumerate(bibkeys)}

# build replacement bibliography (enumerate of items in same order)
tb = None
for s, e in find_env(src, 'thebibliography'):
    tb = (s, e)
if tb:
    body = src[tb[0]:tb[1]]
    items = re.split(r'\\bibitem\{[^}]*\}', body)[1:]
    items = [it.replace('\\end{thebibliography}','').replace('\\begin{thebibliography}{99}','').strip()
             .replace('\\begin{thebibliography}{9}','').replace('\\begin{thebibliography}{999}','')
             .replace('\\begin{thebibliography}{10}','').strip() for it in items]
    newbib = '\\begin{enumerate}\n' + '\n'.join('\\item ' + it for it in items) + '\n\\end{enumerate}'
    src = src[:tb[0]] + newbib + src[tb[1]:]

# ---------- figure numbering ----------
figmap = {}
figcount = 0
def fig_replace(mobj):
    global figcount
    block = mobj.group(0)
    figcount += 1
    n = figcount
    lbl = re.search(r'\\label\{([^}]*)\}', block)
    if lbl: figmap[lbl.group(1)] = str(n)
    imgs = re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}', block)
    cap = None
    ci = block.find('\\caption')
    if ci != -1:
        brace = block.find('{', ci)
        cap, _ = balanced(block, brace)
    out = []
    for p in imgs:  # path rewrite: figures/ + pdf->png
        stem = p.rsplit('.', 1)[0]
        ext = 'png' if p.lower().endswith('.pdf') else 'jpg'
        out.append('\\includegraphics{figures/%s.%s}' % (stem, ext))
    if cap:
        out.append('\\emph{Figure %d.} %s' % (n, cap))
    return '\n\n' + '\n\n'.join(out) + '\n'

src = re.sub(r'\\begin{figure}(?:\[[^\]]*\])?.*?\\end{figure}', fig_replace, src, flags=re.S)

# ---------- section numbering ----------
secnummap = {}
secnum, subnum, subsubnum = 0, 0, 0
cur = None
for m in re.finditer(r'\\(section|subsection|subsubsection)(\*?)\s*(?:\[[^\]]*\])?\s*\{', src):
    depth = m.group(1)
    if depth == 'section':
        if not m.group(2):
            secnum += 1; subnum = 0; subsubnum = 0
        cur = '%d' % secnum
    elif depth == 'subsection':
        if not m.group(2): subnum += 1; subsubnum = 0
        cur = '%d.%d' % (secnum, subnum)
    else:
        if not m.group(2): subsubnum += 1
        cur = '%d.%d.%d' % (secnum, subnum, subsubnum)
    after = balanced(src, m.end()-1)[1]
    lm = re.compile(r'\s*\\label\{([^}]*)\}').match(src, after)
    if lm and cur: secnummap[lm.group(1)] = cur

# ---------- equation numbering ----------
eqmap = {}
eqcount = 0
eqs = sorted(list(re.finditer(r'\\begin\{equation\}', src)) +
             list(re.finditer(r'\\begin\{eqnarray\}', src)), key=lambda m: m.start())
for m in eqs:
    eqcount += 1
    endtok = '\\end{' + m.group(0)[7:-1] + '}'
    e = src.find(endtok, m.end())
    lbl = re.search(r'\\label\{([^}]*)\}', src[m.end():e])
    if lbl: eqmap[lbl.group(1)] = str(eqcount)

# ---------- global substitutions ----------
def cite_sub(m):
    keys = [k.strip() for k in m.group(1).split(',') if k.strip()]
    nums = [str(citenum.get(k, '?'+k)) for k in keys]
    return '[' + ', '.join(nums) + ']'
src = re.sub(r'\\cite\{([^}]*)\}', cite_sub, src)

def ref_sub(m):
    k = m.group(1)
    if k in figmap: return figmap[k]
    if k in eqmap: return eqmap[k]
    if k in secnummap: return secnummap[k]
    return '??REF:%s??' % k
src = re.sub(r'\\ref\{([^}]*)\}', ref_sub, src)

# indented env -> quote
src = src.replace('\\begin{indented}', '\\begin{quote}').replace('\\end{indented}', '\\end{quote}')
src = re.sub(r'\\item\[\]', r'\\\\', src)

# strip vskip/vspace lines
src = re.sub(r'\\v(skip|space)\*?(\[[^\]]*\])?\s*[\d.]+\s*(pc|pt|em|mm|cm)?', '', src)

open(sys.argv[2], 'w', encoding='utf-8').write(src)
print('figures: %d, bibitems: %d, sections mapped: %d, equations: %d'
      % (figcount, len(bibkeys), len(secnummap), eqcount))
