"""Convert the LaTeX journal paper (main.tex) into an editable Word file in IEEE layout.

Needs pandoc and an up-to-date main.aux (run `latexmk -pdf main.tex` first): citation,
figure, table, section and equation numbers are taken from the LaTeX build so the Word
file uses exactly the same numbering as the PDF.

    python docs/paper/to_docx.py   ->   docs/CBWA_IEEE_Journal_Paper.docx
"""
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "CBWA_IEEE_Journal_Paper.docx"

# Page geometry (twentieths of a point): A4, IEEE-style margins, 4.2 mm column gap.
PAGE = '<w:pgSz w:w="11906" w:h="16838"/>' \
       '<w:pgMar w:top="1077" w:right="907" w:bottom="1440" w:left="907" w:header="567" w:footer="567" w:gutter="0"/>'
TEXT_TW = 11906 - 2 * 907                 # text width in twips
COL_TW = (TEXT_TW - 238) // 2             # one column
TEXT_CM, COL_CM = 17.4, 8.5               # figure widths (slightly inside the frames)

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
MARK_TITLE, MARK_WIDE_ON, MARK_WIDE_OFF = "ZZTITLEENDZZ", "ZZWIDESTARTZZ", "ZZWIDEENDZZ"


def balanced(s, i):
    """Return (content, end) of the {...} group starting at s[i] == '{'."""
    assert s[i] == "{", s[i:i + 30]
    depth = 0
    for j in range(i, len(s)):
        depth += {"{": 1, "}": -1}.get(s[j], 0)
        if depth == 0:
            return s[i + 1:j], j + 1
    raise ValueError("unbalanced braces")


def arg(s, cmd):
    """Content of the first \\cmd{...} in s (balanced), or None."""
    m = re.search(r"\\" + cmd + r"\s*(\[[^\]]*\])?\{", s)
    return balanced(s, m.end() - 1)[0] if m else None


def load_labels():
    aux = (HERE / "main.aux").read_text()
    labels = {}
    for m in re.finditer(r"\\newlabel\{([^}]*)\}\{\{(.*?)\}\{", aux):
        labels[m.group(1)] = re.sub(r"\\mbox\s*\{(.*)\}", r"\1", m.group(2))
    return labels


def preprocess(tex, labels):
    bib = re.findall(r"\\bibitem\{([^}]*)\}", tex)
    cite_no = {k: i + 1 for i, k in enumerate(bib)}
    title = arg(tex, "title")
    body = tex[tex.index("\\maketitle") + len("\\maketitle"):tex.index("\\end{document}")]

    # Abstract and index terms as bold IEEE-style paragraphs.
    abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", body, re.S).group(1).strip()
    keywords = re.search(r"\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}", body, re.S).group(1).strip()
    body = re.sub(r"\\begin\{abstract\}.*?\\end\{IEEEkeywords\}",
                  lambda _: f"\\textbf{{\\textit{{Abstract}}---{abstract}}}\n\n"
                            f"\\textbf{{\\textit{{Index Terms}}---{keywords}}}\n\n", body, flags=re.S)

    # Algorithm -> one paragraph with numbered lines.
    def algorithm(m):
        lines, n, depth = [], 0, 0
        for raw in m.group(0).splitlines():
            raw = raw.strip()
            if raw.startswith("\\Require"):
                lines.append("\\textbf{Input:} " + raw[len("\\Require"):].strip())
            elif raw.startswith("\\ForAll"):
                n += 1
                lines.append(f"{n}: \\textbf{{for all}} {arg(raw, 'ForAll')} \\textbf{{do}}")
                depth += 1
            elif raw.startswith("\\EndFor"):
                n += 1
                depth -= 1
                lines.append(f"{n}: \\textbf{{end for}}")
            elif raw.startswith("\\State"):
                n += 1
                lines.append(f"{n}: " + "\\quad " * depth + raw[len("\\State"):].strip())
        cap = arg(m.group(0), "caption")
        return "\n\n\\textbf{Algorithm " + labels["alg:cbwa"] + ".} " + cap + " \\\\\n" + \
               " \\\\\n".join(lines) + "\n\n"
    body = re.sub(r"\\begin\{algorithm\}.*?\\end\{algorithm\}", algorithm, body, flags=re.S)

    # Propositions -> italic label + text.
    k = 0
    def proposition(m):
        nonlocal k
        k += 1
        name = f" ({m.group(2)})" if m.group(2) else ""
        text = re.sub(r"\\label\{[^}]*\}", "", m.group(3)).strip()
        return f"\n\n\\textit{{Proposition {k}{name}:}} {text}\n\n"
    body = re.sub(r"\\begin\{proposition\}(\[(.*?)\])?(.*?)\\end\{proposition\}", proposition, body, flags=re.S)

    # Numbered display equations (same order as LaTeX's counter).
    e = 0
    def equation(m):
        nonlocal e
        e += 1
        lab = re.search(r"\\label\{([^}]*)\}", m.group(1))
        if lab:
            assert labels[lab.group(1)] == str(e), (lab.group(1), e)
        inner = re.sub(r"\\label\{[^}]*\}", "", m.group(1)).strip()
        return f"\\[ {inner} \\qquad ({e}) \\]"
    body = re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", equation, body, flags=re.S)

    # Floats.
    def floats(m):
        kind, star, inner = m.group(1), m.group(2), m.group(4)
        lab = re.search(r"\\label\{([^}]*)\}", inner)
        num = labels[lab.group(1)] if lab else "?"
        cap = arg(inner, "caption")
        if kind == "figure":
            w = re.search(r"\\includegraphics\[width=([^\]]*)\]\{([^}]*)\}", inner)
            frac = w.group(1).replace("\\textwidth", "").replace("\\columnwidth", "")
            width = (float(frac) if frac else 1.0) * (TEXT_CM if "textwidth" in w.group(1) else COL_CM)
            out = ("\\begin{figure}\n\\centering\n"
                   f"\\includegraphics[width={width:.1f}cm]{{{w.group(2)}}}\n"
                   f"\\caption{{Fig. {num}. {cap}}}\n\\end{{figure}}\n")
        else:
            tab = re.search(r"\\begin\{tabular\}.*\\end\{tabular\}", inner, re.S).group(0)
            spec_m = re.match(r"\\begin\{tabular\}\{", tab)
            spec, end = balanced(tab, spec_m.end() - 1)
            tab = "\\begin{tabular}{" + spec.replace("|", "") + "}" + tab[end:]
            notes = []
            while "\\multicolumn" in tab:
                i = tab.index("\\multicolumn")
                j = i + len("\\multicolumn")
                parts = []
                for _ in range(3):
                    content, j = balanced(tab, tab.index("{", j))
                    parts.append(content)
                notes.append(re.sub(r"\\scriptsize\s*", "", parts[2]))
                row_end = tab.find("\\\\", j)
                stop = row_end + 2 if row_end != -1 and row_end < tab.index("\\end{tabular}") else j
                tab = tab[:i] + tab[stop:]
            tab = re.sub(r"\\midrule\s*\\bottomrule", r"\\bottomrule", tab)
            out = f"\\begin{{table}}\n\\caption{{TABLE {num}. {cap}}}\n{tab}\n\\end{{table}}\n"
            out += "".join(f"\n\\textit{{Note:}} {n}\n" for n in notes)
        if star:
            out = f"\n\n{MARK_WIDE_ON}\n\n{out}\n\n{MARK_WIDE_OFF}\n\n"
        return "\n\n" + out + "\n\n"
    body = re.sub(r"\\begin\{(figure|table)(\*?)\}(\[[^\]]*\])?(.*?)\\end\{\1\2\}", floats, body, flags=re.S)

    # References as plain numbered paragraphs.
    def bibliography(m):
        items = re.split(r"\\bibitem\{[^}]*\}", m.group(1))[1:]
        return "\\section*{References}\n\n" + "".join(
            f"[{i}] {t.strip()}\n\n" for i, t in enumerate(items, 1))
    body = re.sub(r"\\begin\{thebibliography\}\{[^}]*\}(.*?)\\end\{thebibliography\}",
                  lambda m: bibliography(m), body, flags=re.S)

    # Section numbering (I., II., ... and A., B., ...).
    sec = sub = 0
    def heading(m):
        nonlocal sec, sub
        cmd, starred, text = m.group(1), m.group(2), m.group(3)
        if starred:
            return f"\\section*{{{text}}}"
        if cmd == "section":
            sec, sub = sec + 1, 0
            return f"\\section*{{{ROMAN[sec - 1]}. {text}}}"
        sub += 1
        return f"\\subsection*{{{chr(64 + sub)}. {text}}}"
    body = re.sub(r"\\(section|subsection)(\*?)\{([^}]*)\}", heading, body)

    # Citations, cross-references, labels and layout-only commands.
    body = re.sub(r"\\cite\{([^}]*)\}",
                  lambda m: ", ".join(f"[{cite_no[c.strip()]}]" for c in m.group(1).split(",")), body)
    body = re.sub(r"\\eqref\{([^}]*)\}", lambda m: f"({labels[m.group(1)]})", body)
    body = re.sub(r"\\ref\{([^}]*)\}", lambda m: labels[m.group(1)], body)
    body = re.sub(r"\\label\{[^}]*\}", "", body)
    body = re.sub(r"\\IEEEPARstart\{(\w)\}\{(\w+)\}", r"\1\2", body)
    body = re.sub(r"\\(noindent|centering|footnotesize|small)\b\s*", "", body)
    body = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", "", body)

    author = "Tiya Agarwal, Abhishek Goyal, Varsha, and Sangeetha S*"
    front = ("School of Computer Science and Engineering (SCOPE), Vellore Institute of Technology, "
             "Vellore 632014, Tamil Nadu, India\n\n"
             "tiya.agarwal2023@vit.ac.in; abhishek.goyal2023@vit.ac.in; varsha.2023@vitstudent.ac.in; "
             "s.sangeetha@vit.ac.in\n\n"
             "*Corresponding author: Sangeetha S (s.sangeetha@vit.ac.in)\n\n"
             "ORCID: Tiya Agarwal, https://orcid.org/0009-0006-8610-2818\n\n" + MARK_TITLE + "\n\n")
    preamble = "\\documentclass{article}\n\\usepackage{amsmath,amssymb}\n" \
               f"\\title{{{title}}}\n\\author{{{author}}}\n\\begin{{document}}\n\\maketitle\n"
    return preamble + front + body + "\n\\end{document}\n"


STYLE_RPR = {  # styleId -> (size in half-points, extra run properties)
    "Normal": (20, ""), "BodyText": (20, ""), "FirstParagraph": (20, ""), "Compact": (16, ""),
    "Title": (48, ""), "Author": (22, ""), "Heading1": (20, "<w:smallCaps/>"),
    "Heading2": (20, "<w:i/>"), "TableCaption": (16, "<w:smallCaps/>"), "ImageCaption": (16, ""),
    "Caption": (16, ""),
}
STYLE_PPR = {
    "Normal": '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="both"/>',
    "BodyText": '<w:spacing w:before="0" w:after="0"/><w:ind w:firstLine="202"/><w:jc w:val="both"/>',
    "FirstParagraph": '<w:spacing w:before="0" w:after="0"/><w:ind w:firstLine="202"/><w:jc w:val="both"/>',
    "Compact": '<w:spacing w:before="0" w:after="0"/><w:ind w:left="0" w:firstLine="0"/><w:jc w:val="left"/>',
    "Title": '<w:spacing w:before="0" w:after="160"/><w:jc w:val="center"/>',
    "Author": '<w:spacing w:before="0" w:after="80"/><w:jc w:val="center"/>',
    "Heading1": '<w:keepNext/><w:spacing w:before="200" w:after="80"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/>',
    "Heading2": '<w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/>',
    "TableCaption": '<w:keepNext/><w:spacing w:before="160" w:after="60"/><w:ind w:left="0" w:firstLine="0"/><w:jc w:val="center"/>',
    "ImageCaption": '<w:spacing w:before="40" w:after="160"/><w:ind w:left="0" w:firstLine="0"/><w:jc w:val="both"/>',
    "Caption": '<w:spacing w:before="40" w:after="160"/><w:ind w:left="0" w:firstLine="0"/><w:jc w:val="both"/>',
}


def style_reference(path):
    """Write a pandoc reference.docx with Times New Roman and IEEE paragraph styles."""
    with open(path, "wb") as f:
        subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"],
                       stdout=f, check=True)
    z = zipfile.ZipFile(path)
    files = {n: z.read(n) for n in z.namelist()}
    z.close()
    styles = files["word/styles.xml"].decode()
    font = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/>'
    styles = re.sub(r"<w:rFonts [^>]*/>", font, styles)
    styles = re.sub(r'<w:color w:val="[0-9A-Fa-f]{6}"[^>]*/>', '<w:color w:val="000000"/>', styles)
    for sid in STYLE_RPR:
        m = re.search(rf'<w:style [^>]*w:styleId="{sid}"[^>]*>.*?</w:style>', styles, re.S)
        if not m:
            continue
        block = m.group(0)
        size, extra = STYLE_RPR[sid]
        rpr = f'<w:rPr>{font}{extra}<w:b w:val="{1 if sid == "Title" else 0}"/>' \
              f'<w:color w:val="000000"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>'
        block = re.sub(r"<w:rPr>.*?</w:rPr>", "", block, flags=re.S)
        block = re.sub(r"<w:pPr>.*?</w:pPr>|<w:pPr/>", "", block, flags=re.S)
        block = block.replace("</w:style>", f"<w:pPr>{STYLE_PPR.get(sid, '')}</w:pPr>{rpr}</w:style>")
        styles = styles.replace(m.group(0), block)
    files["word/styles.xml"] = styles.encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items():
            z.writestr(n, data)


# Child order of w:settings required by the WordprocessingML schema (the ones pandoc writes).
SETTINGS_ORDER = ["writeProtection", "view", "zoom", "removePersonalInformation", "removeDateAndTime",
                  "embedTrueTypeFonts", "embedSystemFonts", "saveSubsetFonts", "mirrorMargins",
                  "hideSpellingErrors", "hideGrammaticalErrors", "activeWritingStyle", "proofState",
                  "attachedTemplate", "linkStyles", "stylePaneFormatFilter", "stylePaneSortMethod",
                  "documentType", "trackRevisions", "doNotTrackMoves", "doNotTrackFormatting",
                  "documentProtection", "defaultTabStop", "autoHyphenation",
                  "drawingGridHorizontalSpacing", "drawingGridVerticalSpacing",
                  "displayHorizontalDrawingGridEvery", "displayVerticalDrawingGridEvery",
                  "characterSpacingControl", "savePreviewPicture", "updateFields", "hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars",
                  "rsids", "mathPr", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats",
                  "shapeDefaults", "decimalSymbol", "listSeparator"]


def sort_settings(xml_bytes):
    from lxml import etree
    root = etree.fromstring(xml_bytes)
    rank = {name: i for i, name in enumerate(SETTINGS_ORDER)}
    children = list(root)
    for c in children:
        root.remove(c)
    for c in sorted(children, key=lambda c: rank.get(etree.QName(c).localname, len(rank))):
        root.append(c)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def sect(cols, continuous=True):
    kind = '<w:type w:val="continuous"/>' if continuous else ""
    return f'<w:sectPr>{kind}{PAGE}<w:cols w:num="{cols}" w:space="238"/></w:sectPr>'


def postprocess(path):
    z = zipfile.ZipFile(path)
    files = {n: z.read(n) for n in z.namelist()}
    z.close()
    doc = files["word/document.xml"].decode()

    # Fit every table to its column (or to the page width inside a wide section),
    # sharing the width out in proportion to each column's longest cell text.
    def fit(m):
        table, pos = m.group(0), m.start()
        wide = doc.count(MARK_WIDE_ON, 0, pos) > doc.count(MARK_WIDE_OFF, 0, pos)
        target = TEXT_TW if wide else COL_TW
        ncol = len(re.findall(r"<w:gridCol ", table))
        longest, word = [4] * ncol, [3] * ncol
        for row in re.findall(r"<w:tr>.*?</w:tr>", table, re.S):
            for c, cell in enumerate(re.findall(r"<w:tc>.*?</w:tc>", row, re.S)[:ncol]):
                text = "".join(re.findall(r"<(?:w|m):t[^>]*>([^<]*)<", cell))
                longest[c] = max(longest[c], min(len(text), 45))
                word[c] = max([word[c]] + [len(t) for t in text.split()])
        # Every column at least fits its longest word (8 pt text, ~85 twips a character,
        # plus cell margins); the rest of the width is shared by text length.
        minw = [w * 85 + 140 for w in word]
        if sum(minw) >= target:
            widths = [int(target * w / sum(minw)) for w in minw]
        else:
            extra = target - sum(minw)
            widths = [int(m_ + extra * l / sum(longest)) for m_, l in zip(minw, longest)]
        grid = "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>"
        table = re.sub(r"<w:tblGrid>.*?</w:tblGrid>", grid, table, flags=re.S)
        caption = re.search(r'<w:tblCaption [^>]*/>', table)
        tblpr = ('<w:tblPr><w:tblStyle w:val="Table"/>'
                 f'<w:tblW w:type="dxa" w:w="{target}"/><w:jc w:val="center"/>'
                 '<w:tblBorders><w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                 '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/></w:tblBorders>'
                 '<w:tblLayout w:type="fixed"/>'
                 '<w:tblCellMar><w:left w:w="57" w:type="dxa"/><w:right w:w="57" w:type="dxa"/></w:tblCellMar>'
                 '<w:tblLook w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="0" w:val="0020"/>'
                 + (caption.group(0) if caption else "") + "</w:tblPr>")
        table = re.sub(r"<w:tblPr>.*?</w:tblPr>", lambda _: tblpr, table, count=1, flags=re.S)
        def cells(row):
            k = iter(widths)
            return re.sub(r"<w:tcPr ?/>|<w:tcPr>", lambda _: f'<w:tcPr><w:tcW w:type="dxa" w:w="{next(k, widths[-1])}"/>'
                          + ("</w:tcPr>" if _.group(0).endswith("/>") else ""), row.group(0))
        table = re.sub(r"<w:tr>.*?</w:tr>", cells, table, flags=re.S)
        # Math inside tables at the table's 8 pt size.
        return re.sub(r"<m:r>(<m:rPr>.*?</m:rPr>)?",
                      lambda r: "<m:r>" + (r.group(1) or "") +
                      '<w:rPr><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>', table, flags=re.S)
    doc = re.sub(r"<w:tbl>.*?</w:tbl>", fit, doc, flags=re.S)

    def marker(text, sectpr):
        pat = rf"<w:p>(?:(?!<w:p>).)*?{text}.*?</w:p>"
        new = f'<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>{sectpr}</w:pPr></w:p>'
        return re.subn(pat, lambda _: new, doc, flags=re.S)

    doc, n = marker(MARK_TITLE, sect(1, continuous=False))
    assert n == 1
    doc, n_on = marker(MARK_WIDE_ON, sect(2))
    doc, n_off = marker(MARK_WIDE_OFF, sect(1))
    assert n_on == n_off, (n_on, n_off)
    doc = re.sub(r"<w:sectPr>.*?</w:sectPr>\s*</w:body>", sect(2) + "</w:body>", doc, flags=re.S) \
        if re.search(r"<w:sectPr>.*?</w:sectPr>\s*</w:body>", doc, re.S) \
        else re.sub(r"<w:sectPr\b.*?</w:sectPr>\s*</w:body>|<w:sectPr\s*/>\s*</w:body>",
                    sect(2) + "</w:body>", doc, flags=re.S)

    def set_ppr(p, xml):
        """Put indent/alignment (already in schema order) right after the paragraph style."""
        if "<w:pPr>" not in p:
            return re.sub(r"<w:p>", "<w:p><w:pPr>" + xml + "</w:pPr>", p, count=1)
        ppr = re.search(r"<w:pPr>.*?</w:pPr>", p, re.S).group(0)
        new = re.sub(r"<w:(ind|jc) [^>]*/>", "", ppr)
        style = re.search(r"<w:pStyle [^>]*/>", new)
        at = style.end() if style else len("<w:pPr>")
        return p.replace(ppr, new[:at] + xml + new[at:], 1)

    def set_size(p, half_points):
        """Font size on every run, placed where the schema allows it inside w:rPr."""
        sz = f'<w:sz w:val="{half_points}"/><w:szCs w:val="{half_points}"/>'
        def run(m):
            r = m.group(0)
            if "<w:rPr>" not in r:
                return r.replace("<w:r>", f"<w:r><w:rPr>{sz}</w:rPr>", 1)
            rpr = re.search(r"<w:rPr>.*?</w:rPr>", r, re.S).group(0)
            body = re.sub(r"<w:szCs? [^>]*/>", "", rpr[len("<w:rPr>"):-len("</w:rPr>")])
            cut = re.search(r"<w:(highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath)\b", body)
            at = cut.start() if cut else len(body)
            return r.replace(rpr, "<w:rPr>" + body[:at] + sz + body[at:] + "</w:rPr>", 1)
        return re.sub(r"<w:r>.*?</w:r>", run, p, flags=re.S)

    # Front matter (before the title-section break): centred, no indent, 9 pt.
    head, rest = doc.split(sect(1, continuous=False), 1)
    def centre(p):
        if "Title" in p or "Author" in p:
            return p
        return set_size(set_ppr(p, '<w:ind w:firstLine="0"/><w:jc w:val="center"/>'), 18)
    head = re.sub(r"<w:p>.*?</w:p>", lambda m: centre(m.group(0)), head, flags=re.S)
    doc = head + sect(1, continuous=False) + rest

    # References: 8 pt with hanging indent.
    i = doc.find(">References<")
    if i != -1:
        start = doc.find("</w:p>", i) + len("</w:p>")
        refs = re.sub(r"<w:p>.*?</w:p>",
                      lambda m: set_size(set_ppr(m.group(0), '<w:ind w:left="300" w:hanging="300"/>'), 16),
                      doc[start:], flags=re.S)
        doc = doc[:start] + refs

    # Schema-order fixes for pandoc quirks, so Word gets a strictly valid file.
    doc = re.sub(r'(<m:endChr [^>]*/>)(<m:sepChr [^>]*/>)', r"\2\1", doc)          # begChr, sepChr, endChr
    doc = re.sub(r'(<m:sty [^>]*/>)(<m:scr [^>]*/>)', r"\2\1", doc)                # scr before sty
    styles = files["word/styles.xml"].decode()
    styles = re.sub(r"(<w:rPr>(?:(?!</w:rPr>).)*?)&gt;", r"\1", styles, flags=re.S)  # stray '>' text
    styles = re.sub(r"(<w:vAlign [^>]*/>)(\s*)(<w:tcBorders>.*?</w:tcBorders>)", r"\3\2\1", styles, flags=re.S)
    styles = re.sub(r"(<w:jc [^>]*/>)(\s*)(<w:spacing [^>]*/>)", r"\3\2\1", styles)
    files["word/styles.xml"] = styles.encode()
    files["word/settings.xml"] = sort_settings(files["word/settings.xml"])
    if "word/numbering.xml" in files:
        files["word/numbering.xml"] = re.sub(
            r'<w:nsid w:val="([0-9A-Fa-f]+)"',
            lambda m: f'<w:nsid w:val="{m.group(1).zfill(8).upper()}"',
            files["word/numbering.xml"].decode()).encode()

    ct = files["[Content_Types].xml"].decode()
    if 'Extension="png"' not in ct:
        ct = ct.replace("<Types ", "<Types ", 1).replace(
            "<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
        files["[Content_Types].xml"] = ct.encode()

    files["word/document.xml"] = doc.encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n_, data in files.items():
            z.writestr(n_, data)


def main():
    labels = load_labels()
    tex = preprocess((HERE / "main.tex").read_text(), labels)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "pre.tex").write_text(tex)
        style_reference(tmp / "reference.docx")
        subprocess.run(["pandoc", str(tmp / "pre.tex"), "-f", "latex", "-t", "docx",
                        "--reference-doc", str(tmp / "reference.docx"),
                        "--resource-path", str(HERE / "figures"), "-o", str(tmp / "out.docx")],
                       check=True)
        postprocess(tmp / "out.docx")
        shutil.copy(tmp / "out.docx", OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
