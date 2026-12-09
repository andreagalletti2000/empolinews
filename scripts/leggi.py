#!/usr/bin/env python3
"""Titoli di empoli.news per l'app Empoli in Tasca.

Apre le pagine pubbliche del sito con un browser vero (le notizie le carica il sito stesso),
tiene solo titolo, link e categoria, e scrive:
  data/empolinews.json  - elenco e stato del controllo
  data/feed.xml         - lo stesso elenco come feed RSS, letto dal server di Empoli in Tasca
Nessun testo degli articoli e nessuna foto: chi tocca un titolo legge la notizia su empoli.news.

Controllo grafica: se il sito cambia e i titoli non si trovano piu', lo stato diventa "errore",
la routine fallisce (GitHub manda un'email) e si apre una segnalazione nel repository.
"""
import json, re, sys, html, datetime as dt
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = 'https://www.empoli.news'
PAGINE = ['/', '/categoria/news', '/categoria/sport', '/categoria/cosa-fare']
MINIMO = 8            # sotto questo numero di titoli si considera che la grafica sia cambiata
TIENI = 80            # titoli conservati nell'elenco
UA = 'Mozilla/5.0 (compatible; EmpoliInTasca/1.0; +https://empoli.codicegold.it)'
DATI = Path(__file__).resolve().parent.parent / 'data'
LINK = re.compile(r'^/news/[a-z0-9-]+-(\d{4,})$')

def ora():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)

def leggi_pagine():
    trovati, conteggi = {}, {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(user_agent=UA, locale='it-IT')
        pg = ctx.new_page()
        # niente immagini, caratteri e pubblicita': servono solo i titoli
        pg.route('**/*', lambda r: r.abort() if r.request.resource_type in ('image', 'media', 'font') else r.continue_())
        for percorso in PAGINE:
            n = 0
            try:
                # la home e' pesante: basta che la pagina inizi a caricarsi, poi si aspettano i titoli
                pg.goto(BASE + percorso, wait_until='commit', timeout=60000)
                pg.wait_for_selector('h3 a[href^="/news/"]', state='attached', timeout=40000)
                pg.wait_for_timeout(2500)  # gli elenchi arrivano a blocchi
                voci = pg.eval_on_selector_all('div.entry', '''els => els.map(e => {
                    const t = e.querySelector('.entry-title a, h3 a, h4 a');
                    const c = e.querySelector('.entry-categories a');
                    return t ? [t.getAttribute('href') || '', t.textContent.trim(), c ? c.textContent.trim() : ''] : null;
                }).filter(Boolean)''')
                for href, titolo, cat in voci:
                    m = LINK.match(href.split('?')[0])
                    titolo = re.sub(r'\s+', ' ', titolo)
                    if not m or len(titolo) < 12:
                        continue
                    n += 1
                    trovati.setdefault(m.group(1), {'id': int(m.group(1)), 'titolo': titolo[:220], 'url': BASE + href.split('?')[0], 'categoria': cat[:60]})
            except Exception as e:
                print(f'{percorso}: {e}', file=sys.stderr)
            conteggi[percorso] = n
        b.close()
    return list(trovati.values()), conteggi

def scrivi_feed(voci, quando):
    righe = []
    for v in voci:
        pub = dt.datetime.fromisoformat(v['visto']).strftime('%a, %d %b %Y %H:%M:%S +0000')
        righe.append('<item><title>%s</title><link>%s</link><guid isPermaLink="true">%s</guid><pubDate>%s</pubDate>%s</item>' % (
            html.escape(v['titolo']), html.escape(v['url']), html.escape(v['url']), pub,
            '<category>%s</category>' % html.escape(v['categoria']) if v.get('categoria') else ''))
    (DATI / 'feed.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        '<title>Empoli.news (titoli)</title><link>https://www.empoli.news/</link>'
        '<description>Titoli e link di empoli.news per Empoli in Tasca</description>'
        '<lastBuildDate>%s</lastBuildDate>%s</channel></rss>\n' % (quando.strftime('%a, %d %b %Y %H:%M:%S +0000'), ''.join(righe)), encoding='utf-8')

def main():
    DATI.mkdir(exist_ok=True)
    f = DATI / 'empolinews.json'
    vecchio = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    prima = {v['id']: v for v in vecchio.get('voci', [])}
    adesso = ora()
    nuovi, conteggi = leggi_pagine()

    for v in nuovi:
        # empoli.news non mostra la data nell'elenco: si usa il momento in cui il titolo compare la prima volta
        v['visto'] = prima.get(v['id'], {}).get('visto') or adesso.isoformat()
    unione = {v['id']: v for v in vecchio.get('voci', [])}
    unione.update({v['id']: v for v in nuovi})
    voci = sorted(unione.values(), key=lambda v: v['id'], reverse=True)[:TIENI]

    ok = len(nuovi) >= MINIMO
    stato = {
        'stato': 'ok' if ok else 'errore',
        'messaggio': f'{len(nuovi)} titoli letti' if ok else f'solo {len(nuovi)} titoli trovati: forse empoli.news ha cambiato grafica',
        'controllo': adesso.isoformat(),
        'pagine': conteggi,
        'ultimo_ok': adesso.isoformat() if ok else vecchio.get('ultimo_ok'),
    }
    # se il controllo fallisce si tengono i titoli gia' letti, cosi' l'app non resta vuota
    f.write_text(json.dumps({**stato, 'voci': voci if ok else vecchio.get('voci', [])}, ensure_ascii=False, indent=1), encoding='utf-8')
    if ok:
        scrivi_feed(voci, adesso)
    print(stato['messaggio'], conteggi)
    (DATI / '.stato').write_text(stato['stato'])
    return 0 if ok else 2

if __name__ == '__main__':
    sys.exit(main())
