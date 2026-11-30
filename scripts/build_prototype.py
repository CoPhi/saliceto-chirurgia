#!/usr/bin/env python3
"""Prototipo di allineamento riga per riga — Chirurgia, Libro V.

Ingressi (percorsi relativi alla radice del repository):

  sources/Libro_V.docx                  documento Word del responsabile del prototipo
  data/tabella_traslitterazione.tsv     tabella di conversione greco → latino

Uscite:

  data/libro_v_righe.json   un record per ogni rigo del manoscritto, con i tre strati
  data/libro_v_righe.csv    gli stessi dati in formato tabellare
  data/libro_v_note.json    le note del documento, numerate
  docs/index.html           pagina statica del prototipo

Uso:  python3 scripts/build_prototype.py
Richiede: Python 3, pandoc, pacchetto rapidfuzz.
"""
import csv
import html
import json
import re
import subprocess
import sys
import unicodedata as U
from pathlib import Path

from rapidfuzz.distance import Levenshtein

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "sources" / "Libro_V.docx"
TABLE = ROOT / "data" / "tabella_traslitterazione.tsv"
NOTE = "\ue000"  # segnaposto di un richiamo di nota nel flusso di caratteri
HY = "\ue001"    # parola interpretativa che prosegue nel rigo successivo

# ---------------------------------------------------------------- lettura AST

FMT = {"Strong": "b", "Emph": "i", "Superscript": "sup", "Subscript": "sub",
       "Strikeout": "s", "Underline": "u"}


def flatten(inlines, fmt=frozenset(), out=None, notes=None):
    """Appiattisce gli inline in una lista di (carattere, formati, n. nota)."""
    if out is None:
        out = []
    for x in inlines:
        t, c = x["t"], x.get("c")
        if t == "Str":
            out.extend((ch, fmt, None) for ch in c)
        elif t in ("Space", "SoftBreak", "LineBreak"):
            out.append((" ", fmt, None))
        elif t in FMT:
            flatten(c, fmt | {FMT[t]}, out, notes)
        elif t == "Note":
            notes.append(c)
            out.append((NOTE, frozenset(), len(notes)))
        elif t in ("Span", "Link"):
            flatten(c[1], fmt, out, notes)
        elif t == "Quoted":
            q = ("“", "”") if c[0]["t"] == "DoubleQuote" else ("‘", "’")
            out.append((q[0], fmt, None))
            flatten(c[1], fmt, out, notes)
            out.append((q[1], fmt, None))
        else:
            raise ValueError("inline non previsto: " + t)
    return out


def is_greek(chars):
    s = "".join(c[0] for c in chars)
    g = len(re.findall(r"[Ͱ-Ͽἀ-῿]", s))
    return g > len(re.findall(r"[A-Za-z]", s))


def render(chars, conv=None):
    """Rende in HTML una lista di caratteri formattati."""
    order = ["b", "i", "u", "s", "sup", "sub"]
    tag = {"b": "b", "i": "i", "u": "u", "s": "s", "sup": "sup", "sub": "sub"}
    out, cur = [], []
    for ch, fmt, note in chars:
        if ch == HY:
            while cur:
                out.append("</%s>" % tag[cur.pop()])
            out.append('<span class="hy" aria-hidden="true"></span>')
            continue
        if ch == NOTE:
            while cur:
                out.append("</%s>" % tag[cur.pop()])
            out.append('<a class="nc" href="#n%d" id="r%d">%d</a>' % (note, note, note)
                       if conv != "plain" else "")
            continue
        want = [f for f in order if f in fmt]
        k = 0
        while k < len(cur) and k < len(want) and cur[k] == want[k]:
            k += 1
        while len(cur) > k:
            out.append("</%s>" % tag[cur.pop()])
        for f in want[k:]:
            out.append("<%s>" % tag[f])
            cur.append(f)
        out.append(html.escape(ch, quote=False))
    while cur:
        out.append("</%s>" % tag[cur.pop()])
    return "".join(out)


def strip_sp(chars):
    a, b = 0, len(chars)
    while a < b and chars[a][0] == " ":
        a += 1
    while b > a and chars[b - 1][0] == " ":
        b -= 1
    return chars[a:b]


# ------------------------------------------------------- traslitterazione

# lettere di base, usate per le chiavi fonetiche dell'allineamento
BASE = set("αβγδεζηθικλμνξοπρσςϲτυφχψω")


def load_table(path=TABLE):
    """Legge la tabella del responsabile e ne ricava, oltre alle corrispondenze
    esplicite, la regola compositiva (lettera di base + segni diacritici)."""
    exact, base, mark = {}, {}, {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            g = U.normalize("NFD", row["greco"])
            l = U.normalize("NFD", row["latino"])
            exact[U.normalize("NFC", g)] = U.normalize("NFC", l)
            if len(g) == 1:
                base[g] = l
    for g, l in exact.items():
        g, l = U.normalize("NFD", g), U.normalize("NFD", l)
        if len(g) == 2 and g[0] in base and l.startswith(base[g[0]]):
            mark.setdefault(g[1], l[len(base[g[0]]):])
    mark.setdefault("\u0345", "")
    return exact, base, mark


EXACT, TBASE, TMARK = load_table()


def translit_char(ch):
    """Tabella del responsabile; combinazioni assenti ricavate per composizione;
    maiuscole conservate; punto alto reso con i due punti (come su Allographica)."""
    if ch in "\u00b7\u0387":
        return ":"
    low = ch.lower()
    upper = ch != low
    if low in EXACT:
        r = EXACT[low]
    else:
        out = []
        for d in U.normalize("NFD", low):
            out.append(TBASE.get(d, TMARK.get(d, d)))
        r = U.normalize("NFC", "".join(out))
    return r[0].upper() + r[1:] if upper and r else r


def translit(chars):
    return [(translit_char(ch) if ch != NOTE else ch, fmt, None if ch != NOTE else n)
            for ch, fmt, n in chars if ch != NOTE]


# ------------------------------------------------- chiavi per l'allineamento

def squeeze(triples):
    """Riduce le lettere doppie, ma solo all'interno della stessa parola:
    una parola di una sola lettera (e, a, o) non deve fondersi con la vicina."""
    out, prev = [], None
    for k, ref, tok in triples:
        if out and out[-1][0] == k and k.isalpha() and tok == prev:
            continue
        out.append((k, ref))
        prev = tok
    return out


def greek_key(units):
    """units: lista di (carattere, riferimento). Restituisce una chiave
    fonetica approssimata, con il riferimento di ogni carattere chiave."""
    b, tok = [], 0
    for ch, ref in units:
        if "\ue100" <= ch <= "\ue8ff":
            b.append((ch, ref, tok))
            continue
        if ch.isspace():
            tok += 1
        for d in U.normalize("NFD", ch.lower()):
            if d in BASE:
                b.append((d, ref, tok))
    two = {"ου": "u", "αι": "e", "ει": "i", "οι": "i", "μπ": "b", "ντ": "d",
           "γγ": "g", "γκ": "g", "τζ": "z", "αυ": "av", "ευ": "ev"}
    cross = {"ου": "uu", "αι": "ee", "ει": "ii", "οι": "ii", "μπ": "mb", "ντ": "nd",
             "γγ": "ng", "γκ": "ng", "τζ": "tz"}
    one = {"α": "a", "β": "v", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "i",
           "θ": "t", "ι": "i", "κ": "c", "λ": "l", "μ": "m", "ν": "n", "ξ": "s",
           "ο": "o", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "ϲ": "s", "τ": "t",
           "υ": "i", "φ": "f", "χ": "c", "ψ": "s", "ω": "o"}
    out, i = [], 0
    while i < len(b):
        pair = b[i][0] + (b[i + 1][0] if i + 1 < len(b) else "")
        same = i + 1 < len(b) and b[i][2] == b[i + 1][2]
        if pair in two and same and b[i][1] == b[i + 1][1]:
            out.extend((k, b[i][1], b[i][2]) for k in two[pair])
            i += 2
        elif pair in cross and same:  # digramma a cavallo di due righi: un valore per rigo
            out.append((cross[pair][0], b[i][1], b[i][2]))
            out.append((cross[pair][1], b[i + 1][1], b[i][2]))
            i += 2
        else:
            out.append((one.get(b[i][0], b[i][0]), b[i][1], b[i][2]))
            i += 1
    return squeeze(out)


def latin_key(units):
    """units: lista di (carattere, riferimento, parola)."""
    out, depth = [], 0
    s = [("z" if ch in "çÇ" else U.normalize("NFD", ch.lower())[0], ref, tok)
         for ch, ref, tok in units]
    i = 0
    while i < len(s):
        ch, ref, tok = s[i]
        nxt = "".join(c for c, _, _ in s[i + 1:i + 4])
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth = max(0, depth - 1)
        elif depth:
            pass
        elif "\ue100" <= ch <= "\ue8ff":
            out.append((ch, ref, tok))
        elif ch == "q":
            out.append(("c", ref, tok))
            if nxt.startswith("(u)"):
                i += 3
            elif nxt.startswith("u"):
                i += 1
        elif ch == "h":
            pass
        elif ch in "jy":
            out.append(("i", ref, tok))
        elif ch == "x":
            out.append(("s", ref, tok))
        elif ch == "k":
            out.append(("c", ref, tok))
        elif ch.isalpha():
            out.append((ch, ref, tok))
        i += 1
    return squeeze(out)


def align(gk, ik):
    """Per ogni posizione della chiave latina, la posizione greca allineata."""
    a = "".join(k for k, _ in gk)
    b = "".join(k for k, _ in ik)
    m = [0] * (len(b) + 1)
    eq = [False] * (len(b) + 1)
    for tag, i1, i2, j1, j2 in Levenshtein.opcodes(a, b):
        if tag in ("equal", "replace"):
            for d in range(j2 - j1):
                m[j1 + d] = i1 + d
                eq[j1 + d] = tag == "equal"
        elif tag == "insert":
            for j in range(j1, j2):
                m[j] = min(i1, len(a) - 1)
    return m, eq


def refine(glines):
    """Rifinitura locale ai confini di rigo. Una parola passa al rigo vicino, oppure
    viene divisa se la parola greca è spezzata, quando così ciascun rigo
    interpretativo somiglia di più al proprio rigo greco."""
    for ln in glines:
        ln["gkey"] = "".join(k for k, _ in greek_key([(c[0], 0) for c in ln["chars"] if c[0] != NOTE]))

    def cost(ln, words):
        return Levenshtein.distance(ln["gkey"], "".join(w["key"] for w in words))

    def split_end(words):
        return bool(words) and bool(words[-1]["chars"]) and words[-1]["chars"][-1][0] == HY

    def cut(w, pos):
        """Divide la parola prima del suo pos-esimo carattere chiave."""
        ci = w["kc"][pos][0]
        while ci > 0 and w["chars"][ci - 1][0] in "([<" + NOTE:
            ci -= 1
        if ci == 0:
            return None
        one = dict(w, chars=w["chars"][:ci] + [(HY, frozenset(), None)],
                   kc=[(c, k) for c, k in w["kc"] if c < ci])
        two = dict(w, chars=w["chars"][ci:], kc=[(c - ci, k) for c, k in w["kc"] if c >= ci])
        for part in (one, two):
            part["key"] = "".join(k for _, k in part["kc"])
        two.pop("rubric", None)
        two.pop("pstart", None)
        return (one, two) if one["key"] and two["key"] else None

    moved = cuts = 0
    for _ in range(3):
        changed = False
        for a, b in zip(glines, glines[1:]):
            wa, wb = a["words"], b["words"]
            if not wa or not wb or split_end(wa):
                continue
            best, pick = cost(a, wa) + cost(b, wb), None
            # ultima parola di a (con le integrazioni che la seguono) → inizio di b
            ka = len(wa) - 1
            while ka > 0 and not wa[ka]["key"]:
                ka -= 1
            if ka > 0 and wa[ka]["key"]:
                c = cost(a, wa[:ka]) + cost(b, wa[ka:] + wb)
                if c < best:
                    best, pick = c, (wa[:ka], wa[ka:] + wb, "move")
            # prima parola di b (con le integrazioni che la precedono) → fine di a
            kb = 0
            while kb < len(wb) - 1 and not wb[kb]["key"]:
                kb += 1
            if kb < len(wb) - 1 and wb[kb]["key"] and not split_end(wb[:kb + 1]) \
                    and not any(w.get("pstart") for w in wb[:kb + 1]):
                c = cost(a, wa + wb[:kb + 1]) + cost(b, wb[kb + 1:])
                if c < best:
                    best, pick = c, (wa + wb[:kb + 1], wb[kb + 1:], "move")
            # parola greca spezzata e nessuna divisione nell'interpretativa
            if b["cont"]:
                for side, k in (("a", len(wa) - 1), ("b", 0)):
                    w = (wa if side == "a" else wb)[k]
                    if w["chars"] and w["chars"][-1][0] == HY:
                        continue
                    for pos in range(1, len(w.get("kc", []))):
                        parts = cut(w, pos)
                        if not parts:
                            continue
                        na = (wa[:-1] if side == "a" else wa) + [parts[0]]
                        nb = [parts[1]] + (wb if side == "a" else wb[1:])
                        c = cost(a, na) + cost(b, nb)
                        if c < best:
                            best, pick = c, (na, nb, "cut")
            if pick:
                a["words"], b["words"] = pick[0], pick[1]
                moved += pick[2] == "move"
                cuts += pick[2] == "cut"
                changed = True
        if not changed:
            break
    return moved, cuts


# ---------------------------------------------------------------- struttura

FOLIO = re.compile(r" ?//(\d+[rv])([12])// ?")


def parse_greek(paras):
    """Divide i paragrafi greci in righe del manoscritto."""
    lines, problems = [], []
    state = {"folio": "140r", "col": "", "n": None}

    def new_line(pi):
        lines.append({"folio": state["folio"], "col": state["col"], "n": state["n"],
                      "chars": [], "para": pi, "paras": {pi}, "pstart": False,
                      "cont": False})

    for pi, chars in paras:
        s = "".join(c[0] for c in chars)
        if not lines:
            new_line(pi)
        elif lines[-1]["chars"] and any(c[0].strip() for c in lines[-1]["chars"]):
            # il paragrafo precedente non termina con un segno di fine rigo
            # i paragrafi del documento sono blocchi redazionali: il rigo continua
            lines[-1]["chars"].append((" ", frozenset(), None))
            lines[-1]["paras"].add(pi)
        else:
            lines[-1]["para"] = pi
            lines[-1]["paras"] = {pi}
        lines[-1]["pstart"] = True
        i = 0
        while i < len(s):
            m = FOLIO.match(s, i)
            if m:
                if any(c[0].strip() for c in lines[-1]["chars"]):
                    new_line(pi)
                state.update(folio=m.group(1), col=m.group(2), n=1)
                lines[-1].update(folio=m.group(1), col=m.group(2), n=1)
                i = m.end()
                continue
            if s[i] == "|":
                left = i > 0 and s[i - 1] not in " |/" + NOTE
                dbl = s.startswith("||", i)
                j = i + (2 if dbl else 1)
                num = None
                if dbl:
                    k = j
                    while k < len(s) and s[k] == " ":
                        k += 1
                    k2 = k
                    while k2 < len(s) and s[k2].isdigit() and "sup" in chars[k2][1]:
                        k2 += 1
                    if k2 > k:
                        num, j = int(s[k:k2]), k2
                # il numero in apice dopo || indica il rigo che si chiude
                if num is not None:
                    if state["n"] is not None and state["n"] != num:
                        problems.append("c. %s%s: rigo contato %d, numerato %d"
                                        % (state["folio"], state["col"], state["n"], num))
                        # colonna che riprende a metà: rinumera a ritroso fino all'inizio
                        k = len(lines) - 1
                        if all(l["n"] is not None and l["n"] <= state["n"] for l in lines[-state["n"]:]) \
                                and lines[-state["n"]]["n"] == 1 and num > state["n"]:
                            for d in range(state["n"]):
                                lines[k - d]["n"] = num - d
                    if state["n"] is None:
                        lines[-1]["n"] = num
                    state["n"] = num + 1
                else:
                    state["n"] = None if state["n"] is None else state["n"] + 1
                new_line(pi)
                # parola spezzata: nessuno spazio né prima né dopo il segno di fine rigo
                mf = re.match(r"//\d+[rv][12]//", s[j:])
                k = j + (mf.end() if mf else 0)
                lines[-1]["cont"] = bool(left and k < len(s) and s[k] not in " |" + NOTE)
                i = j
                continue
            lines[-1]["chars"].append(chars[i])
            i += 1
    # numerazione a ritroso per le righe iniziali prive di numero
    first = next(k for k, ln in enumerate(lines) if ln["n"] is not None)
    for k in range(first - 1, -1, -1):
        lines[k]["n"] = lines[k + 1]["n"] - 1
    for ln in lines:
        ln["chars"] = strip_sp(ln["chars"])
    while lines and not lines[-1]["chars"]:
        lines.pop()
    return lines, problems


def parse_latin(chars):
    """Parole del paragrafo interpretativo; le indicazioni di carta diventano ancore."""
    s = "".join(c[0] for c in chars)
    words, cur, i = [], [], 0

    def flush():
        nonlocal cur
        if cur:
            words.append({"chars": cur, "anchor": None})
            cur = []

    while i < len(s):
        m = FOLIO.match(s, i)
        if m:
            flush()
            words.append({"chars": [], "anchor": m.group(1) + m.group(2)})
            i = m.end()
        elif s[i] == " ":
            flush()
            i += 1
        else:
            cur.append(chars[i])
            i += 1
    flush()
    return words


def main():
    doc = json.loads(subprocess.run(["pandoc", str(SOURCE), "-t", "json"], check=True,
                                    capture_output=True).stdout.decode("utf-8"))
    notes = []
    paras = [flatten(b["c"], notes=notes) for b in doc["blocks"] if b["t"] == "Para"]
    kinds = [is_greek(p) for p in paras]

    # blocchi: serie di paragrafi greci seguita dalla serie interpretativa
    blocks, i = [], 0
    while i < len(paras):
        j = i
        while j < len(paras) and kinds[j]:
            j += 1
        k = j
        while k < len(paras) and not kinds[k]:
            k += 1
        blocks.append((list(range(i, j)), list(range(j, k))))
        i = k

    glines, problems = parse_greek([(pi, paras[pi]) for pi in range(len(paras)) if kinds[pi]])
    for li, ln in enumerate(glines):
        ln["words"] = []
        ln["idx"] = li
    by_para = {}
    for ln in glines:
        for p in ln["paras"]:
            by_para.setdefault(p, []).append(ln["idx"])

    anchors = {}

    def anchor_char(name):
        return chr(0xE100 + anchors.setdefault(name, len(anchors)))

    rubrics = []  # (indice di riga, testo della rubrica interpretativa)
    for gp, lp in blocks:
        # unità greche: caratteri con riferimento alla riga
        lset = sorted({li for p in gp for li in by_para.get(p, [])})
        gunits, prev = [], None
        for li in lset:
            ln = glines[li]
            key = ln["folio"] + ln["col"]
            if prev is not None and key != prev and ln["col"]:
                gunits.extend((anchor_char(key), li) for _ in range(3))
            prev = key
            gunits.extend((c[0], li) for c in ln["chars"] if c[0] != NOTE)
        words = []
        for p in lp:
            ws = parse_latin(paras[p])
            if ws:
                ws[0]["pstart"] = True
                if all("b" in c[1] for c in ws[0]["chars"] if c[0] != NOTE):
                    ws[0]["rubric"] = True
            words.extend(ws)
        iunits = []
        for wi, w in enumerate(words):
            if w["anchor"]:
                iunits.extend((anchor_char(w["anchor"]), (wi, None), wi) for _ in range(3))
            iunits.extend((c[0], (wi, ci), wi) for ci, c in enumerate(w["chars"]) if c[0] != NOTE)
        gk, ik = greek_key(gunits), latin_key(iunits)
        m, eq = align(gk, ik)
        wline, wtot, weq = {}, {}, {}
        lcov, ltot = {}, {}
        for _, li in gk:
            ltot[li] = ltot.get(li, 0) + 1
        wkeys = {}
        for j, (kc, (wi, ci)) in enumerate(ik):
            if ci is not None:
                wkeys.setdefault(wi, []).append((j, ci))
                words[wi].setdefault("kc", []).append((ci, kc))
            wline.setdefault(wi, gk[m[j]][1])
            wtot[wi] = wtot.get(wi, 0) + 1
            if eq[j]:
                if wi not in weq:
                    wline[wi] = gk[m[j]][1]  # primo carattere coincidente
                weq[wi] = weq.get(wi, 0) + 1
                lcov[gk[m[j]][1]] = lcov.get(gk[m[j]][1], 0) + 1
        # parole ben agganciate: almeno metà dei caratteri coincide e il rigo
        # greco è coperto per almeno un terzo (esclude i passi ripetuti nel greco)
        good = {wi for wi in wline
                if weq.get(wi, 0) * 2 >= wtot[wi]
                and lcov.get(wline[wi], 0) * 3 >= ltot.get(wline[wi], 1)}
        idx = [wi for wi, w in enumerate(words) if not w["anchor"]]
        k = 0
        while k < len(idx):
            if idx[k] in good:
                k += 1
                continue
            e = k
            while e < len(idx) and idx[e] not in good:
                e += 1
            before = wline[idx[k - 1]] if k > 0 else None
            after = wline[idx[e]] if e < len(idx) else None
            run = idx[k:e]
            # integrazioni e parole incerte: con la parola buona successiva,
            # salvo le incerte della prima metà di una serie lunga
            for pos, wi in enumerate(run):
                keyless = wi not in wtot
                if after is None or (before is not None and not keyless
                                     and len(run) > 3 and pos < len(run) // 2):
                    wline[wi] = before if before is not None else lset[0]
                else:
                    wline[wi] = after
            k = e
        last = lset[0]
        for wi, w in enumerate(words):
            if w["anchor"]:
                continue
            li = max(wline[wi], last)
            # divisione della parola secondo la divisione della parola greca
            cuts = []
            if wi in good:
                cur = li
                for pos, (j, ci) in enumerate(wkeys.get(wi, [])):
                    lj = gk[m[j]][1]
                    if pos and lj > cur and glines[lj]["cont"]:
                        while ci > 0 and w["chars"][ci - 1][0] in "([<" + NOTE:
                            ci -= 1
                        if ci > (cuts[-1][0] if cuts else 0):
                            cuts.append((ci, lj))
                            cur = lj
            start = 0
            for ci, lj in cuts + [(len(w["chars"]), None)]:
                part = dict(w, chars=w["chars"][start:ci],
                            kc=[(c - start, k) for c, k in w.get("kc", []) if start <= c < ci])
                part["key"] = "".join(k for _, k in part["kc"])
                if start:
                    part.pop("pstart", None)
                if start:
                    part.pop("rubric", None)
                if lj is not None:
                    part["chars"] = part["chars"] + [(HY, frozenset(), None)]
                glines[li]["words"].append(part)
                last = li
                if lj is not None:
                    li, start = lj, ci

    moved = refine(glines)
    for ln in glines:
        if any(w.get("rubric") for w in ln["words"]):
            rubrics.append(ln["idx"])

    # ------------------------------------------------------------ uscita dati
    def plain(chars):
        return "".join(c[0] for c in chars if c[0] not in (NOTE, HY))

    data = []
    for ln in glines:
        lat = []
        for w in ln["words"]:
            if lat:
                lat.append((" ", frozenset(), None))
            lat.extend(w["chars"])
        ln["lat"] = lat
        ln["brk"] = bool(lat) and lat[-1][0] == HY
        ln["tr"] = translit(ln["chars"])
        data.append({"carta": ln["folio"], "colonna": ln["col"], "riga": ln["n"],
                     "greco": plain(ln["chars"]), "traslitterazione": plain(ln["tr"]),
                     "interpretativa": plain(lat), "parola_spezzata_a_fine_rigo": ln["brk"]})
    with open(ROOT / "data" / "libro_v_righe.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(ROOT / "data" / "libro_v_righe.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)

    note_html, note_data = [], []
    for n, blocks_ in enumerate(notes, 1):
        body = " ".join(render(flatten(b["c"], notes=[])) for b in blocks_ if b["t"] == "Para")
        note_html.append('<li id="n%d"><a class="nb" href="#r%d">%d</a> %s</li>' % (n, n, n, body))
        note_data.append({"n": n, "testo": " ".join(
            plain(flatten(b["c"], notes=[])) for b in blocks_ if b["t"] == "Para")})
    with open(ROOT / "data" / "libro_v_note.json", "w", encoding="utf-8") as f:
        json.dump(note_data, f, ensure_ascii=False, indent=1)
        f.write("\n")

    from page import build_page  # noqa: E402
    out = build_page(glines, sorted(set(rubrics)), note_html, render)
    (ROOT / "docs" / "index.html").write_text(out, encoding="utf-8")

    empty = sum(1 for ln in glines if not ln["words"])
    print("righe: %d  note: %d  righe senza interpretativa: %d" % (len(glines), len(notes), empty))
    print("rifinitura locale: %d parole spostate, %d divise" % moved)
    print("problemi di numerazione: %d" % len(problems))
    for p in problems:
        print("  -", p)
    return glines


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
