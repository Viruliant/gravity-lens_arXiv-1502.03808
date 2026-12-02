# LaTeX -> Markdown conversion notes

How `arXiv-1502.03808v2.md` was produced from the arXiv source tarball (`arXiv-1502.03808v2.tar.gz`, an `iopart`-class physics paper with figures, display math, and a manual `thebibliography`).

## Pipeline

1. **Extract** the tarball and stage figures in `figures/` (all JPGs kept as-is; vector PDF figures rasterized to PNG with ghostscript at 200 dpi, since markdown viewers can't display PDFs):

   ```sh
   nix shell nixpkgs#ghostscript -c gs -dNOPAUSE -dBATCH -sDEVICE=png16m -r200 -o figures/Foo.png Foo.pdf
   ```

2. **Preprocess the `.tex` with `prep.py`** - this is the key step. Pandoc handles ordinary LaTeX well, but IOP-style constructs (figure floats, `\cite` into a manual bibliography, `\ref` to sections/figures/equations) degrade into raw HTML or vanish. So the script rewrites them *before* pandoc sees them:
   - figure environments -> `\includegraphics{figures/…}` paragraphs + an italic caption line numbered in document order (`*Figure N.* caption`)
   - `\cite{key,…}` -> numbered `[1, 2, …]` built from `\bibitem` order
   - `\ref{key}` -> plain numbers for sections (`3.3`), figures (`15`), and equations (`23`), computed in document order
   - `thebibliography` environment -> a plain `\begin{enumerate}` list
   - IOP `indented` environment -> `quote`

3. **Convert with pandoc**: `pandoc file.tex -f latex -t gfm --wrap=none -o arXiv-1502.03808v2.md`. Single pass, no warnings needed from it.

4. **Post-process with `post.py`**:
   - pandoc 3.x writes "GFM-faithful" math (`$`…`$` inline, ` ```math ` fences for display); rewritten to the classic, more portable `$…$` / `$$…$$`
   - strips leftover `\label{…}` inside math
   - unescapes citation/bracket backslashes
   - rebuilds the title / authors / affiliation / abstract header (pandoc otherwise dumps the `abstract` environment into metadata and drops it)

## Verify

- `grep` the output for leftovers: `<span`, ` ```math `, `$`\`, `\label{`, `\[` - all should be 0
- Parse the result back: `pandoc arXiv-1502.03808v2.md -f gfm -t json | grep -c '"t":"Math"'` - inline-math node count should be stable and large; a low count means math spans broke during parsing

## Known limitations

- Cross-references are plain numbers, not links (GitHub strips custom heading anchors)
- Display equation numbers from the original are not shown in the document body, only referenced inline
- Script paths and the source filename are hardcoded; adjust at the top of each script for reuse

## IOP macro / KaTeX cleanup pass (`fixmd.py`, `fixover.py`)

`iopart.cls` leaks non-standard macros into the math that markdown renderers (GitHub's KaTeX, Obsidian) reject. A post-conversion cleanup applies:

- strip `\fl` (IOP flush-left marker inside equations) and leftover `\nonumber` tags
- delete blank lines inside `$$…$$` blocks — parsers treat them as paragraph breaks and close the math prematurely (only safe inside delimited math, which is why a naive global regex for this is risky)
- legacy TeX syntax: `{\bf x}` → `\mathbf{x}`, `{a \over b}` → `\frac{a}{b}` (`fixover.py` brace-matches operands, handles nesting, ignores escaped `\{ \}`)

Re-verify after: `grep -c '\\fl\|\\nonumber\|{\\bf\|\\over' arXiv-1502.03808v2.md` should be 0, and the pandoc round-trip Math count should not drop. A pre-cleanup copy is kept as `paper.md.bak`.
