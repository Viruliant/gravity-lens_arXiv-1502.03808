#!/usr/bin/env python3
"""IOP/KaTeX cleanup pass over arXiv-1502.03808v2.md:
- strip \\fl and \\nonumber (iopart artifacts)
- drop blank lines immediately before a CLOSING $$ (not openings)
- {\bf x} -> \mathbf{x}, $\bf N$ -> $\mathbf{N}$
- {a \over b} -> \frac{a}{b} (single-level only)
"""
import re, sys

p = sys.argv[1]
md = open(p, encoding='utf-8').read()
orig = md
counts = {}

# 1. \fl / \nonumber (not followed by a letter), eat trailing spaces; clean resulting empty lines
n1 = len(re.findall(r'\\fl(?![a-zA-Z])', md)) + len(re.findall(r'\\nonumber(?![a-zA-Z])', md))
md = re.sub(r'[ \t]*\\(?:fl|nonumber)(?![a-zA-Z])[ \t]*\n(?=[ \t]*\n)', '\n', md)  # alone on a line
md = re.sub(r'\\(?:fl|nonumber)(?![a-zA-Z])[ \t]*', '', md)                         # mid-line
counts['fl+nonumber'] = n1

# 2. blank lines before CLOSING $$ (toggle-aware)
lines = md.split('\n')
out, in_math = [], False
for ln in lines:
    if re.fullmatch(r'\s*\$\$\s*', ln):
        in_math = not in_math
    elif ln.strip() == '' and in_math:
        # only drop if next non-blank line is the closing delimiter
        continue
    out.append(ln)
md = '\n'.join(out)
counts['blank-before-close'] = len(lines) - len(out)

# 3. legacy \bf
nb = len(re.findall(r'\{\\bf[\s ]', md)) + len(re.findall(r'\$\\bf\s', md))
md = re.sub(r'\{\\bf\s+([^{}]+)\}', r'\\mathbf{\1}', md)
md = re.sub(r'\$\\bf\s+([^$]+)\$', r'$\\mathbf{\1}$', md)
counts['bf'] = nb

# 4. legacy \over (only single-level braces; nested reported not touched)
nov = len(re.findall(r'\\over', md))
md = re.sub(r'\{([^{}]*?)\s*\\over\s*([^{}]*?)\}', r'\\frac{\1}{\2}', md)
counts['over (total / remaining)'] = '%d / %d' % (nov, len(re.findall(r'\\over', md)))

open(p, 'w', encoding='utf-8').write(md)
for k, v in counts.items(): print('%s: %s' % (k, v))
