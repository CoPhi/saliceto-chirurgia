# saliceto-chirurgia v0.1

Edizione digitale del Libro V della *Chirurgia* (volgarizzamento italo-romanzo in caratteri greci). Responsabile del prototipo: Antonio Pagliara. Lavoro in corso, realizzato con l’ausilio dell’AI e non ancora sottoposto a revisione. Diritti di Antonio Pagliara: edizione, dati e documentazione con licenza CC BY-SA 4.0, codice con licenza MIT (vedi `LICENSE`).

## Contenuto

- `sources/` — documento Word di partenza (`Libro_V.docx`).
- `data/` — tabella di traslitterazione (`.tsv`) e dati allineati per rigo (`.json`, `.csv`), note (`.json`).
- `scripts/` — script che generano dati e pagina: `python3 scripts/build_prototype.py` (richiede Python 3, pandoc, `rapidfuzz`).
- `docs/` — pagina del prototipo (`index.html`).
- `documentation/` — [documentazione del prototipo](documentation/prototipo-riga-per-riga.md).
