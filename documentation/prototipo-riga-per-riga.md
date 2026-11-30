# Prototipo di allineamento riga per riga

*Chirurgia*, Libro V — volgarizzamento italo-romanzo in caratteri greci (testimone Guelf, cc. 140r–157r).
Responsabile del prototipo: Antonio Pagliara (PhD candidate, Dottorato in Italianistica, Dipartimento di Studi Umanistici, Università Ca’ Foscari Venezia). Diritti di Antonio Pagliara: edizione, dati e documentazione con licenza CC BY-SA 4.0, codice con licenza MIT (vedi il file `LICENSE`).

**Avvertenza.** Il lavoro è un *work in progress* realizzato con l’ausilio dell’intelligenza artificiale e non è ancora stato sottoposto a revisione.

Stato del documento: 30 novembre 2026.

## 1. Struttura del repository

| Cartella | Contenuto |
|---|---|
| `sources/` | `Libro_V.docx`, il documento Word di partenza |
| `data/` | tabella di traslitterazione e dati prodotti dagli script |
| `scripts/` | script che generano dati e pagina |
| `docs/` | `index.html`, la pagina del prototipo (cartella servita da GitHub Pages) |
| `documentation/` | questa documentazione |

File in `data/`:

- `tabella_traslitterazione.tsv` — tabella di conversione greco → latino (89 righe, colonne `greco`, `latino`);
- `libro_v_righe.json` e `libro_v_righe.csv` — un record per ogni rigo del manoscritto (1979 righi) con i campi `carta`, `colonna`, `riga`, `greco`, `traslitterazione`, `interpretativa`, `parola_spezzata_a_fine_rigo`;
- `libro_v_note.json` — le 447 note del documento, numerate, in testo semplice.

## 2. Come rigenerare

```
python3 scripts/build_prototype.py
```

Richiede Python 3, `pandoc` e il pacchetto Python `rapidfuzz`. Lo script legge `sources/Libro_V.docx` e `data/tabella_traslitterazione.tsv`, riscrive i tre file `libro_v_*` in `data/` e `docs/index.html`. `scripts/page.py` contiene il modello HTML, il foglio di stile e il piccolo script dell’interruttore.

## 3. Il documento di partenza

Il documento alterna blocchi in caratteri greci (trascrizione diplomatica) e blocchi in caratteri latini (trascrizione interpretativa): prima l’indice dei dieci capitoli, poi i capitoli. I segni usati nel documento, così come li ha letti lo script:

- strato greco: `|` fine rigo; `||` seguito da un numero in apice ogni cinque righi; `//140v¹//` cambio di carta e colonna; lettere in apice per le lettere soprascritte; iniziali in grassetto;
- strato interpretativo: `( )`, `[ ]`, `< >` e corsivo sono conservati tali e quali;
- note a piè di pagina: conservate con la numerazione del documento (1–447).

I paragrafi del documento Word sono blocchi redazionali e non capoversi del manoscritto: un rigo può proseguire da un paragrafo al successivo.

## 4. Traslitterazione

La norma è la tabella fornita dal responsabile (`data/tabella_traslitterazione.tsv`): conversione grafematica uno a uno, con conservazione dei diacritici (spirito dolce → U+0357, spirito aspro → U+0351, acuto e grave invariati, circonflesso → tilde, dieresi invariata).

Integrazioni e scelte:

- le combinazioni assenti dalla tabella (spirito + accento grave, dieresi + tilde) sono ricavate per composizione dalle regole della tabella stessa;
- le maiuscole sono conservate (Κάπλ → Kápl);
- il punto alto `·` è reso con i due punti `:`, come nell’edizione di riferimento su Allographica (<https://allographica.eu/manuale-di-costruzione-navale/>); il sito è il riferimento per sciogliere lacune e contraddizioni della tabella;
- due sviste della tabella originale sono state corrette nel TSV: nella riga dell’omicron con tilde la colonna greca conteneva una `o` latina; la riga `σ/c/ς` è stata divisa in tre righe (σ, sigma lunato ϲ, ς).

## 5. Divisione in righi e numerazione

Ogni `|` chiude un rigo. Il numero in apice dopo `||` è stato interpretato come il numero del rigo che si chiude: è l’unica lettura con cui il conteggio torna in tutte le colonne. Dopo ogni indicazione di carta e colonna la numerazione riparte da 1.

Punti da verificare:

- la prima colonna (inizio del libro) è etichettata «c. 140r» senza numero di colonna, perché il documento non lo indica; i suoi righi sono numerati a ritroso a partire dal primo numero esplicito;
- in quattro punti il conteggio dei righi non coincide con il numero esplicito, che è stato comunque seguito: c. 147r², c. 148v¹, c. 148v², c. 154r² (in quest’ultimo caso la colonna riprende dopo l’inserto anatomico delle cc. 152v–154r, nota 345, e i righi sono stati rinumerati di conseguenza);
- nel tratto finale del capitolo VIII (c. 152v¹) il documento non segna i fine rigo: il passo compare come un unico rigo lungo.

## 6. Allineamento dell’interpretativa ai righi

La trascrizione interpretativa non porta i fine rigo. Per distribuirla sui righi greci:

1. greco e interpretativa sono ridotti a una chiave fonetica approssimata (per esempio ου → u, αι → e, μπ → b, ντ → d, τζ → z, κ → c; nell’interpretativa ç → z, q(u) → c, caduta di h; le integrazioni fra parentesi quadre sono escluse perché non hanno corrispondenza nel greco);
2. le due chiavi sono allineate carattere per carattere (distanza di Levenshtein, libreria `rapidfuzz`), blocco per blocco; le indicazioni di carta presenti in entrambi gli strati servono da ancore;
3. ogni parola è assegnata al rigo del suo primo carattere coincidente; le integrazioni seguono la parola successiva;
4. una rifinitura locale riesamina ogni confine fra due righi: la parola che sta sul confine passa al rigo vicino (o viene divisa, se la parola greca è spezzata) quando così ciascun rigo interpretativo somiglia di più al proprio rigo greco.

Le lettere doppie sono ridotte a una sola soltanto all’interno della stessa parola. In una prima versione la riduzione scavalcava i confini di parola: una congiunzione di una lettera (αἰ, ἐ = «e»; ἀ = «a»; ὅ = «o») a fine rigo si fondeva con la vocale finale della parola precedente e finiva sul rigo successivo. Il difetto riguardava 21 punti (per esempio c. 140r, rr. 3–4) ed è stato corretto; resta dubbio un solo caso, c. 150v¹ r. 27, dove il rigo greco si chiude con σοῦπερφλουητάτ ἐ e l’interpretativa legge «superfluitat(e)» seguita da «e» sul rigo successivo.

Nei passi che il copista ha scritto due volte e che l’interpretativa riporta una volta sola (cc. 147v–148r, c. 148v²; note 220, 231, 245) i righi ripetuti restano senza interpretativa (93 righi in tutto, indicati con un trattino lungo). Ai margini di questi passi qualche parola può risultare spostata di un rigo.

## 7. Divisione delle parole

La divisione segue la parola greca: quando una parola greca è spezzata fra due righi (nel documento, segno di fine rigo senza spazi né prima né dopo), la parola interpretativa è divisa nel punto corrispondente (κα | ουτεριζατιὸν → ca- | uterization). Le divisioni sono 563.

- Il trattino grigio a fine rigo è un segnale redazionale aggiunto dalla pagina; non è nel manoscritto né nei dati (`parola_spezzata_a_fine_rigo` lo segnala).
- Se al fine rigo greco corrisponde in italiano un confine di parola (ντε | μεδιτζύναι → de | mediçine), non c’è divisione.
- Con una consonante doppia a cavallo di rigo (ρεσολβέρ | ρε) e una sola consonante nell’interpretativa, la consonante resta sul primo rigo (resolver- | e).

## 8. La pagina

`docs/index.html` è un unico file statico in italiano, modellato sull’edizione Allographica citata sopra: per ogni rigo si leggono il greco (nero), la traslitterazione (grigio, nascosta finché non si attiva l’interruttore «Traslitterazione») e l’interpretativa (blu). Sono presenti intestazioni di carta e colonna, numeri di rigo, navigazione per indice e capitoli I–X, note a margine, avvertenza sul lavoro in corso e licenza. Il carattere Gentium Plus è caricato da Google Fonts.

Le note stanno nel margine destro, all’altezza del rigo che le richiama. Quando due note si sovrapporrebbero, la seconda scende quanto basta (in una quarantina di casi); passando il puntatore sul richiamo si evidenzia la nota, e viceversa. Le note sono mostrate sempre per intero. Sotto i 900 pixel di larghezza il margine non c’è: le note si aprono sotto il rigo toccando il numero di richiamo. Senza JavaScript le note compaiono sotto il rigo.

## 9. Limiti noti e passi successivi

- L’allineamento è automatico e non è stato rivisto rigo per rigo.
- Le sottolineature puntinate presenti in 29 punti delle note non sono conservate nella conversione.
- Non c’è ancora l’allineamento parola per parola, previsto come passo successivo.
