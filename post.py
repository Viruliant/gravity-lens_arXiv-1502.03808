#!/usr/bin/env python3
"""Post-process pandoc GFM output for BHLensRev1:
- strip equation label spans
- unescape citation brackets
- convert GFM-faithful math ($`x`$, ```math fences) to classic $...$/$$...$$
- prepend title/authors/abstract header
"""
import re, sys, subprocess

md = open('arXiv-1502.03808v2.md', encoding='utf-8').read()
tex = open(sys.argv[1], encoding='utf-8').read()

def balanced(text, start):
    i, depth = start, 0
    while i < len(text):
        c = text[i]
        if c == '\\': i += 2; continue
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return text[start+1:i], i+1
        i += 1
    raise ValueError

# 1. label spans
md = re.sub(r'\n?<span id="eq:[^>]*></span>', '', md)

# 2. citation brackets and escaped literal brackets
md = re.sub(r'\\\[(\d+(?:,\s*\d+)*)\\\]', r'[\1]', md)
md = md.replace('\\[', '[').replace('\\]', ']')

# 3a. display math fences -> $$ ... $$
def fence_sub(m):
    i, body = m.group('i'), m.group('body')
    return '%s$$\n%s\n%s$$' % (i, body, i)
md = re.sub(r'(?m)^(?P<i>[ ]*)```[ ]?math[ ]*\n(?P<body>.*?)\n^(?P=i)```[ ]*$', fence_sub, md, flags=re.S)

# 3b. inline math
md = re.sub(r'\$`([^`]+?)`\$', r'$\1$', md)

# 3c. residual \label inside math
md = re.sub(r'\\label\{[^}]*\}', '', md)

# 4. header from tex
def grab(cmd):
    j = tex.find('\\' + cmd)
    b = tex.find('{', j)
    return balanced(tex, b)[0]

title = grab('title')
# optional arg of \title already consumed? find main title: \title[...]{...}
jt = tex.find('\\title')
if jt != -1:
    b = tex.find('{', tex.find(']', jt))
    title = balanced(tex, b)[0]
author = grab('author')
addresses = re.findall(r'\\address\{([^}]*(?:\{[^}]*\}[^}]*)*)\}', tex)
ead = grab('ead') if '\\ead{' in tex else ''
abs_start = tex.find('\\begin{abstract}')
abs_body = tex[tex.find('}', abs_start)+1:tex.find('\\end{abstract}')]

# convert header pieces with one pandoc pass
frag = '\n\n'.join([
    title,
    author.replace('$^1$', '¹').replace('$^2$', '²'),
    '\n\n'.join(a.replace('$^1$', '¹').replace('$^2$', '²').replace('\\ ', ' ') for a in addresses),
    ead,
    'ABSTRACTMARK',
    abs_body,
])
open('/tmp/opencode/frag.tex', 'w', encoding='utf-8').write(frag)
out = subprocess.run(['pandoc', '-f', 'latex', '-t', 'gfm', '--wrap=none',
                      '/tmp/opencode/frag.tex'], capture_output=True, text=True).stdout
parts = out.split('ABSTRACTMARK')
head = parts[0].strip()
abstract = parts[1].strip()

# remove leftover journal quote block (comes first in md); rebuild order
lines = md.split('\n')
end_q = 0
while end_q < len(lines) and (lines[end_q].startswith('>') or not lines[end_q].strip()):
    end_q += 1
quote = '\n'.join(lines[:end_q]).strip()
rest = '\n'.join(lines[end_q:]).strip()

# ensure abstract/refs are proper headings
header = '# %s\n\n%s\n\n%s\n\n## Abstract\n\n%s\n' % (
    head.split('\n\n')[0].lstrip('# '),
    '\n\n'.join(head.split('\n\n')[1:]),
    quote,
    abstract)
final = header + '\n' + rest + '\n'
final = final.replace('## References', '# References') if '## References' in final else final
open('arXiv-1502.03808v2.md', 'w', encoding='utf-8').write(final)
print('done. lines:', final.count('\n'))
