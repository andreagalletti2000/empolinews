# empolinews

Titoli di [empoli.news](https://www.empoli.news/) per l'app **Empoli in Tasca** (empoli.codicegold.it).

Ogni 15 minuti una routine di GitHub apre le pagine pubbliche del sito con un browser e salva solo **titolo, link e categoria** delle notizie in `data/feed.xml` (RSS) e `data/empolinews.json`. Nessun testo né foto degli articoli: dall'app si apre la notizia su empoli.news.

**Controllo grafica**: se i titoli trovati sono meno di 8, la routine fallisce, apre una segnalazione con l'etichetta `grafica` e lascia nell'elenco gli ultimi titoli letti. La segnalazione si chiude da sola quando la lettura torna regolare.

La data degli articoli non compare negli elenchi del sito: si usa il momento in cui il titolo viene visto la prima volta.

Per richieste della redazione di empoli.news: info@codicegold.it
