# App Android CineLibero — piano di lavoro (piano 2)

**Goal:** app unica per telefono e chiavetta Android TV 14 che mostra il catalogo, apre le fonti nel modo più veloce possibile e riproduce dentro l'app i film "Guarda subito".

**Spec:** `docs/specs/2026-12-01-cinelibero-design.md` §5. L'utente non può misurare i tempi sulla chiavetta (2 dic 2026): si usano le stime del catalogo e si ottimizza tutto ciò che dipende da noi.

## Architettura
- `core/` — Kotlin puro (JVM), testato in locale: modello del catalogo, lettura JSON, sezioni e filtri, ricerca, "Da vedere/Già visti", testi della scheda, piano di avvio di una fonte.
- `app/` — Android (Compose + Media3), compilato solo su GitHub Actions (qui Google Maven è bloccato). `settings.gradle.kts` include `app` solo se `ANDROID_HOME` è definito.
- Workflow `app.yml`: test `core`, build APK, pubblicazione nella release `app` come `cinelibero.apk`.

## Scelte per la velocità
1. **Avvio istantaneo:** il catalogo resta in cache su disco e si mostra subito; l'aggiornamento parte in background con `If-None-Match` (ETag), quindi se non è cambiato non si scarica niente.
2. **Liste precalcolate** in memoria al caricamento (indici per genere, regista, attore, sezione): aprire una lista non costa niente.
3. **Fonti ordinate dalla più veloce**, prima "Guarda subito".
4. **Lettore interno riscaldato:** quando il cursore si ferma su una scheda con fonte diretta, l'app apre in anticipo la connessione al server (DNS+TLS) così al clic il video parte prima. Buffer d'avvio ridotto a 0,5 s.
5. **Apertura app esterne in un passo:** l'app trova l'app ufficiale installata per nome (non serve conoscerne il pacchetto), prova la ricerca diretta del titolo dentro quell'app; se non è supportata apre l'app e copia il titolo negli appunti con un avviso "Cerca: …". YouTube apre direttamente la playlist o il video. App non installata → pagina Play Store.

## Accesso al catalogo privato
Token GitHub "fine-grained" in sola lettura sul solo repository `CINE-LIBERO`, salvato come secret `CATALOG_TOKEN` e inserito nell'APK al momento della build (l'APK resta nella release privata). Nessun token da digitare col telecomando.

## Firma
Chiave di firma fissa nel repository privato (`app/cinelibero.keystore`), così gli aggiornamenti si installano sopra la versione precedente.

## Rinviato
- Sincronizzazione "Da vedere" tra telefono e TV via Gist (spec §10): seconda versione. Per ora ogni dispositivo ha la sua lista.

## Test (core)
- lettura di un catalogo reale ridotto; campi mancanti → valori predefiniti
- sezioni: genere, regista, attore, collezione, "Guarda subito", archivi (≤1970), ordinamento per priorità
- ricerca senza accenti su titolo, titolo originale, regista, cast
- Da vedere: aggiungi / visto / togli; un film visto resta segnato
- testi: "~10s · pubblicità · login gratuito", "ep. 1-74 di 74 · completa", "ep. 1-12"
- piano di avvio: diretta → lettore; youtube → playlist; piattaforma installata → ricerca poi app; non installata → Play Store
