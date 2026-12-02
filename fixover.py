#!/usr/bin/env python3
"""Convert every remaining {A \over B} (any nesting) to \frac{A}{B}, innermost-first.
Brace-matching ignores escaped \{ \}."""
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8').read()
n = 0
while '\\over' in s:
    i = s.index('\\over')
    start, depth, j = None, 0, i - 1
    while j >= 0:
        c = s[j]
        if c in '{}' and j > 0 and s[j-1] == '\\':
            j -= 1
        elif c == '}':
            depth += 1
        elif c == '{':
            if depth == 0:
                start = j; break
            depth -= 1
        j -= 1
    end, depth, k = None, 1, start + 1
    while k < len(s):
        c = s[k]
        if c in '{}' and k > 0 and s[k-1] == '\\':
            k += 1
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                end = k; break
        k += 1
    if start is None or end is None:
        sys.exit('unbalanced \\over at offset %d: %r' % (i, s[max(0,i-80):i+80]))
    num, _, den = s[start+1:end].partition('\\over')
    s = s[:start] + '\\frac{%s}{%s}' % (num.strip(), den.strip()) + s[end+1:]
    n += 1
open(p, 'w', encoding='utf-8').write(s)
print('%d \\over conversions' % n)
