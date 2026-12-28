#!/usr/bin/env python3
"""Write src/path_key_tables.blood from Python's Unicode data. Run it from pkg/site."""
import textwrap
import unicodedata as u

chars = [chr(c) for c in range(0x110000) if not 0xD800 <= c <= 0xDFFF]
hangul = range(0xAC00, 0xD7A4)  # Split by arithmetic, not by a table.
marks = []
for c in chars:
    rank = u.combining(c)
    if rank and marks and marks[-1][1] == ord(c) - 1 and marks[-1][2] == rank:
        marks[-1][1] = ord(c)
    elif rank:
        marks.append([ord(c), ord(c), rank])
splits = [(c, u.normalize("NFD", c)) for c in chars if ord(c) not in hangul and u.normalize("NFD", c) != c]


def const(doc, name, rows):
    lines = "\n".join(f"    {line}" for line in textwrap.wrap(" ".join(rows), 116))
    return f'/// {doc}\npriv const {name}: str = """\n{lines}\n    """\n'


with open("src/path_key_tables.blood", "w", encoding="ascii") as out:
    out.write(f"// Unicode {u.unidata_version}, written by tools/unicode_tables.py. Do not edit by hand.\nnamespace bdocs.site\n\n")
    out.write(const("Full canonical decompositions, `character=part,part`, in hex.", "DECOMPOSITIONS",
                    [f"{ord(c):X}=" + ",".join(f"{ord(p):X}" for p in d) for c, d in splits]))
    out.write("\n")
    out.write(const("Canonical combining classes above zero, `first,last=class`, all in hex.", "COMBINING_CLASSES",
                    [f"{a:X},{b:X}={r:X}" for a, b, r in marks]))
