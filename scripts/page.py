"""Pagina HTML statica dell'edizione (prototipo riga per riga)."""

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

CSS = """
:root{--ink:#1c1b19;--muted:#6b7280;--rule:#e4e1da;--paper:#fbfaf7;--lat:#1746c4;--accent:#9a3412}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:4.5rem}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:inherit}
header.top{background:#1d2422;color:#f4f1ea;padding:2.2rem 1.25rem 1.8rem}
header.top .in,main,footer .in{max-width:58rem;margin:0 auto}
header.top h1{font:400 2rem/1.15 "Gentium Plus",Georgia,serif;margin:0 0 .35rem}
header.top p{margin:.15rem 0;color:#cfcabd}
header.top .cur{color:#f4f1ea;margin-top:.8rem}
.warn{background:#fff4d6;border-bottom:1px solid #e9d28a;color:#5b4300;padding:.7rem 1.25rem;font-size:.92rem}
.warn .in{max-width:58rem;margin:0 auto}
nav.bar{position:sticky;top:0;z-index:5;background:rgba(251,250,247,.96);border-bottom:1px solid var(--rule);padding:.55rem 1.25rem}
nav.bar .in{max-width:58rem;margin:0 auto;display:flex;flex-wrap:wrap;gap:.35rem .9rem;align-items:center;font-size:.88rem}
nav.bar a{text-decoration:none;color:var(--muted)}
nav.bar a:hover{color:var(--ink);text-decoration:underline}
nav.bar label{margin-left:auto;display:flex;align-items:center;gap:.45rem;cursor:pointer;font-weight:600}
nav.bar input{width:1.05rem;height:1.05rem;accent-color:var(--lat)}
main{padding:1.5rem 1.25rem 3rem}
.intro{color:#3f3d39;max-width:44rem;font-size:.95rem}
.legend{display:flex;flex-wrap:wrap;gap:.3rem 1.4rem;font-size:.85rem;color:var(--muted);margin:.8rem 0 0}
.legend b{font-weight:600}
.legend .lg{color:var(--ink)} .legend .lt{color:var(--muted)} .legend .li{color:var(--lat)}
h2.ch{font:600 1.15rem/1.3 system-ui,sans-serif;margin:2.4rem 0 .2rem;padding-top:.9rem;border-top:2px solid var(--ink)}
h3.col{font:600 .78rem/1 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);margin:1.7rem 0 .5rem;display:flex;align-items:center;gap:.7rem}
h3.col::after{content:"";flex:1;border-top:1px solid var(--rule)}
.ln{display:grid;grid-template-columns:2.3rem 1fr;column-gap:.6rem;padding:.28rem 0;border-bottom:1px dotted var(--rule)}
.ln .n{grid-row:1 / span 3;font-size:.72rem;color:#b3ada0;text-align:right;padding-top:.3rem;font-variant-numeric:tabular-nums}
.ln.five .n{color:var(--ink);font-weight:700}
.g,.t{font-family:"Gentium Plus","Gentium","SBL Greek","New Athena Unicode",Georgia,serif}
.g{font-size:1.14rem;line-height:1.45}
.t{font-size:1rem;line-height:1.45;color:var(--muted);display:none}
body.tr .t{display:block}
.i{color:var(--lat);font-size:.97rem;line-height:1.45}
.i.none{color:#c4bfb3}\n.hy::after{content:"-";color:#9aa3b5}
.g sup,.t sup{font-size:.72em;line-height:0}
a.nc{font:600 .66rem/1 system-ui,sans-serif;vertical-align:super;color:var(--accent);text-decoration:none;margin:0 .1em;padding:0 .1em}
a.nc:hover,a.nc:focus{text-decoration:underline}
section.notes{margin-top:3rem;border-top:2px solid var(--ink);padding-top:.9rem}
section.notes h2{font:600 1.15rem/1.3 system-ui,sans-serif;margin:0 0 .8rem}
section.notes ol{list-style:none;margin:0;padding:0;font:1rem/1.45 "Gentium Plus",Georgia,serif;columns:24rem 2;column-gap:2.2rem}
section.notes li{break-inside:avoid;margin:0 0 .45rem;padding-left:2.4rem;text-indent:-2.4rem}
section.notes li:target{background:#fff4d6}
a.nb{font-family:system-ui,sans-serif;font-size:.85rem;display:inline-block;width:2rem;margin-right:.4rem;text-align:right;text-indent:0;color:var(--accent);font-weight:600;text-decoration:none}
footer{border-top:1px solid var(--rule);padding:1.4rem 1.25rem 2.5rem;font-size:.88rem;color:var(--muted)}
@media (max-width:540px){.ln{grid-template-columns:1.7rem 1fr}.g{font-size:1.05rem}header.top h1{font-size:1.6rem}}
@media print{nav.bar{position:static}}
"""

JS = """
(function(){var c=document.getElementById('sw');var on=false;
try{on=localStorage.getItem('translit')==='1'}catch(e){}
function set(v){document.body.classList.toggle('tr',v);c.checked=v;try{localStorage.setItem('translit',v?'1':'0')}catch(e){}}
set(on);c.addEventListener('change',function(){set(c.checked)});})();
"""


def build_page(lines, rubrics, notes, render):
    chap = {li: k for k, li in enumerate(rubrics)}
    body, prev, seen = [], None, set()
    body.append('<h2 class="ch" id="indice">Indice dei capitoli</h2>')
    for ln in lines:
        if ln["idx"] in chap:
            k = chap[ln["idx"]]
            body.append('<h2 class="ch" id="cap%d">Capitolo %s</h2>' % (k + 1, ROMAN[k]))
            prev = None
        key = (ln["folio"], ln["col"])
        if key != prev:
            label = "c. %s" % ln["folio"] + (", col. %s" % ln["col"] if ln["col"] else "")
            cid = "c%s%s" % key
            body.append('<h3 class="col"%s>%s</h3>'
                        % ("" if cid in seen else ' id="%s"' % cid, label))
            seen.add(cid)
            prev = key
        n = ln["n"]
        five = " five" if n and n % 5 == 0 else ""
        lat = render(ln["lat"])
        body.append(
            '<div class="ln%s"><span class="n">%s</span><div class="g" lang="grc">%s</div>'
            '<div class="t">%s</div><div class="i%s" lang="it">%s</div></div>'
            % (five, n if n is not None else "", render(ln["chars"]) or "&nbsp;",
               render(ln["tr"], "plain") or "&nbsp;", "" if lat else " none", lat or "–"))
    nav = ['<a href="#indice">Indice</a>'] + \
          ['<a href="#cap%d">%s</a>' % (k + 1, ROMAN[k]) for k in range(len(rubrics))] + \
          ['<a href="#note">Note</a>']
    return """<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chirurgia, Libro V — prototipo (responsabile: Antonio Pagliara)</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Gentium+Plus:ital,wght@0,400;0,700;1,400;1,700&display=swap">
<style>%s</style>
</head>
<body>
<header class="top"><div class="in">
<h1>Guglielmo da Saliceto, <i>Chirurgia</i> · Libro V</h1>
<p>Volgarizzamento italo-romanzo in caratteri greci · testimone Guelf, cc. 140r–157r</p>
<p class="cur">Responsabile del prototipo: Antonio Pagliara</p>
<p>PhD candidate, Dottorato in Italianistica · Dipartimento di Studi Umanistici, Università Ca’ Foscari Venezia</p>
</div></header>
<div class="warn"><div class="in"><b>Avvertenza.</b> Questo lavoro è un <i>work in progress</i> realizzato con l’ausilio dell’intelligenza artificiale e non è ancora stato sottoposto a revisione.</div></div>
<nav class="bar"><div class="in">%s<label><input type="checkbox" id="sw"> Traslitterazione</label></div></nav>
<main>
<p class="intro">Prototipo di allineamento riga per riga. Per ogni rigo del manoscritto si leggono la trascrizione in caratteri greci, la traslitterazione in caratteri latini (attivabile con il comando in alto) e la trascrizione interpretativa. La traslitterazione e la distribuzione della trascrizione interpretativa sui righi sono generate automaticamente; quando una parola greca è spezzata fra due righi, la parola interpretativa è divisa nel punto corrispondente (il trattino grigio a fine rigo è un segnale redazionale, assente nel manoscritto).</p>
<p class="legend"><span class="lg"><b>nero</b> caratteri greci</span><span class="lt"><b>grigio</b> traslitterazione</span><span class="li"><b>blu</b> trascrizione interpretativa</span></p>
%s
<section class="notes" id="note"><h2>Note</h2><ol>
%s
</ol></section>
</main>
<footer><div class="in">© Antonio Pagliara. Edizione distribuita con licenza <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.it" rel="license">Creative Commons Attribuzione – Condividi allo stesso modo 4.0 Internazionale (CC BY-SA 4.0)</a>.</div></footer>
<script>%s</script>
</body>
</html>
""" % (CSS, "".join(nav), "\n".join(body), "\n".join(notes), JS)
