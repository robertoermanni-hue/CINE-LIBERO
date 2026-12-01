# CineLibero — progetto (design)

Data: 1 dicembre 2026 · Stato: bozza da approvare
Nome provvisorio "CineLibero": scelta mia, si cambia quando vuoi.

## 1. Cosa è e perché

App Android per uso esclusivamente personale, su telefono e su chiavetta TV.
Raccoglie in un unico catalogo film, serie e documentari **visibili gratis e
legalmente** (al massimo con registrazione gratuita, pubblicità ammessa ma
dichiarata). Non riproduce flussi protetti: trova il titolo, dice dove si vede,
quanto ci mette a partire e se c'è pubblicità, poi lo apre.

Generi centrali: drammatici, film d'inchiesta, polizieschi e d'indagine,
spy story, serie, documentari. I registi preferiti dell'utente salgono in cima
in ogni lista. Lingue: italiano, più film stranieri (inglese/americani in
primis) anche solo sottotitolati.

## 2. Obiettivi, non-obiettivi, anti-obiettivi

Obiettivi
- Liste che si aprono all'istante anche su una chiavetta economica.
- Scheda informativa ricca senza locandine (vedi §5).
- Per ogni titolo fino a 3+ fonti, ordinate dalla più veloce, con tempo
  d'avvio, pubblicità, login.
- Copertura il più ampia possibile delle raccolte gratuite serie, italiane
  e internazionali, verificate.
- **Costo zero**: nessun servizio a pagamento, nessuna carta di credito.

Non-obiettivi
- Riprodurre dentro l'app i video di RaiPlay, Mediaset, Pluto ecc.
- Pubblicare l'app su Play Store o distribuirla ad altri.
- Locandine e immagini.

Anti-obiettivi (se succede, il progetto è fallito anche se "funziona")
- Fonti non ufficiali o pirata, anche per sbaglio.
- Link morti che l'utente scopre cliccando.
- Liste lente da aprire sulla TV.
- Preferiti che non si possono togliere.

## 3. Vincoli

- Nessuna piattaforma commerciale (RaiPlay, Mediaset Infinity, La7, Pluto,
  Rakuten, Plex, Serially) offre API pubbliche o flussi riproducibili da terzi.
  Per queste l'app fa solo "apri nell'app ufficiale" (deep link).
- I deep link al singolo titolo non funzionano ovunque su Android TV: dove non
  funzionano, l'app apre la piattaforma e mostra il titolo da cercare
  (vedi §7, tabella deep link da verificare).
- Gratuità: TMDB API (gratuita per uso non commerciale, richiede account e
  chiave, obbligo di citare TMDB e JustWatch per i dati "dove vederlo");
  YouTube Data API (quota gratuita giornaliera, progetto Google Cloud senza
  fatturazione); GitHub Actions (gratuito sui repo pubblici; sui privati
  2.000 minuti/mese sul piano Free, il lavoro notturno ne usa ~300-600).
  Nota: alcune fonti segnalano un cambio delle regole di fatturazione GitHub
  a fine ottobre 2026, non confermato dalla documentazione ufficiale. Si
  verifica in fase 1 e si tiene il limite di spesa GitHub a 0 €, così un
  eventuale sforamento blocca il lavoro invece di addebitare.
- Fonti bloccate in Italia (Tubi, Kanopy, BBC iPlayer): niente VPN.

## 4. Approcci considerati

| | Approccio | Pro | Contro |
|---|---|---|---|
| A | App nativa che interroga le fonti in diretta | un solo pezzo | 3-6 s per lista, link morti scoperti tardi |
| **B** | **App nativa + "redazione notturna" su GitHub che prepara il catalogo** | liste istantanee, link controllati ogni notte, fonti senza API gestibili | due pezzi, serve GitHub |
| C | Componente aggiuntivo per Kodi | interfaccia TV già pronta | aprire le app ufficiali da Kodi funziona male |

**Scelto dall'utente: B.** L'utente ha già un account GitHub.

## 5. Come funziona (parti decise con l'utente)

### Schermata principale (TV)
Menu a sinistra che, entrando in una lista, si riduce a colonna di icone:
Cerca · Da vedere · Guarda subito · I miei registi (lista dell'utente) ·
Generi (Drammatici, Inchiesta, Polizieschi, Spy story, Serie, Documentari) ·
Archivi (Restauri, Luce/Teche).

### Lista
Griglia 2×4 = 8 schede per schermata (impostazione "Densità": 6/8/10).
Telefono: una colonna, scorrimento.

### Scheda compatta (in griglia)
```
TITOLO  [✓ se già visto]
Regista · Paese Anno · Durata
Genere · Genere · Sottogenere
Soggetto in due righe, descrittivo, non una recensione.
Fonte1 10s · Fonte2 5s · Fonte3 2s
```
### Scheda aperta (quando il telecomando si ferma sopra)
Stesse righe, più una riga per fonte:
`▶ RaiPlay  ~10s · pubblicità · login gratuito`
Fonti ordinate dalla più veloce. Etichette: tempo d'avvio stimato,
pubblicità (no / breve / interruzioni), login, sottotitoli/lingua,
"scaricabile".

### Due famiglie di fonti
1. **Guarda subito**: file liberi (Internet Archive, Wikimedia Commons /
   WikiFlix, Library of Congress). Lettore interno, avvio ~1-3 s, niente
   pubblicità, scaricabili per la visione offline.
2. **Apri sulla piattaforma**: app ufficiali e canali YouTube ufficiali.
   Avvio ~5-15 s, spesso pubblicità.

### Da vedere / Già visti
- Tasto "Aggiungi" su ogni scheda.
- In "Da vedere": tasto **Visto** (sposta in "Già visti") e **Togli**
  (elimina e basta).
- Nelle altre liste i film visti restano con la ✓.

### Soggetto
Dalla trama italiana TMDB, accorciata a due righe; se manca, trama inglese
tradotta o incipit Wikipedia, con indicazione della provenienza.

### Priorità registi e attori (aggiornato 2 dicembre 2026)
Liste fornite dall'utente: `config/registi.yaml` (43 registi, cinema d'autore
internazionale) e `config/attori.yaml` (49 attori + 3 prioritari: Gian Maria
Volonté, Robert De Niro, Michael Caine). I film di registi e attori entrano
nel catalogo se gratuiti, qualunque sia il genere.
Ogni scheda riporta i primi 6 attori del cast. Ordinamento di ogni lista:
prioritari (priority 2), poi preferiti (1), poi il resto; a parità, la fonte
più veloce, poi l'anno più recente. Nell'app: sezione "I miei attori" accanto
a "I miei registi".

## 6. Architettura

```
GitHub (gratuito)                          Telefono / chiavetta
┌─────────────────────────────┐            ┌──────────────────────────┐
│ Redazione notturna          │  catalogo  │ App Android (Kotlin)     │
│ (GitHub Actions, ogni notte)│ ─────────▶ │ - scarica catalogo       │
│ - legge registi.yaml        │  JSON gz   │ - database locale        │
│ - interroga TMDB, Wikidata, │            │ - interfaccia TV e tel.  │
│   Internet Archive, LoC,    │            │ - lettore interno        │
│   YouTube, pagine archivi   │            │ - deep link alle app     │
│ - controlla i link          │            │ - Da vedere / Già visti  │
│ - pubblica catalogo         │            └──────────────────────────┘
└─────────────────────────────┘
```

Scelte tecniche (mie, correggibili):
- App: Kotlin, Jetpack Compose (versione TV per la chiavetta, normale per il
  telefono), Media3/ExoPlayer per il lettore, Room per il database locale.
  Un'unica APK installata a mano (sideload) su entrambi i dispositivi.
- Redazione: Python, eseguita da GitHub Actions ogni notte. Pubblica il
  catalogo come file JSON compresso (pochi MB) in una "release" del repository.
- Le chiavi TMDB e YouTube stanno nei "Secrets" di GitHub, mai nell'app.

## 7. Censimento fonti (prima stesura)

Stato: ✔ verificato in questa fase · ◻ da verificare in fase 1
(gratuità, accesso dall'Italia, deep link su Android TV, pubblicità).

| Fonte | Famiglia | Lingua | Note | Stato |
|---|---|---|---|---|
| Internet Archive (Feature Films, Film Noir…) | Guarda subito | varie | API pubblica, file scaricabili | ◻ |
| Wikimedia Commons / WikiFlix | Guarda subito | varie | pubblico dominio, base Wikidata | ◻ |
| Library of Congress – National Screening Room | Guarda subito | EN | oltre 550 film 1890-1999, accessibile da tutto il mondo, molti scaricabili | ✔ |
| RaiPlay | Piattaforma | IT | login gratuito, pubblicità | ◻ deep link |
| Mediaset Infinity | Piattaforma | IT | login, pubblicità | ◻ |
| La7.it | Piattaforma | IT | | ◻ |
| Pluto TV | Piattaforma | IT/EN | senza account | ◻ |
| Rakuten TV (gratis) | Piattaforma | IT/EN | | ◻ |
| Plex (gratis) | Piattaforma | EN/IT | | ◻ |
| Serially | Piattaforma | IT | attiva a settembre 2025, account gratuito, pubblicità (esiste piano Premium senza spot: non lo usiamo) | ✔ |
| Arte.tv (italiano) | Piattaforma | IT sott. | | ◻ |
| Istituto Luce / Archivio Luce | Piattaforma | IT | canale YouTube + sito | ◻ |
| Cineteca di Bologna / Il Cinema Ritrovato | Piattaforma | IT | nessuna offerta gratuita permanente trovata; solo iniziative a tempo | ◻ |
| Museo Nazionale del Cinema Torino | — | IT | da capire se ha streaming | ◻ |
| Documentando | Piattaforma | IT | piattaforma gratuita di documentari italiani | ◻ |
| European Film Gateway | Guarda subito | varie | | ◻ |
| Open Culture | indice | EN | è un elenco di link, non una fonte: usato per scoprire titoli | ◻ |
| YouTube: Film&Clips, Videa, Mosfilm, canali ufficiali | Piattaforma | IT/RU sott. | solo canali ufficiali verificati | ◻ |
| MLOL | Piattaforma | IT | serve tessera biblioteca | ◻ |
| MUBI | — | | a pagamento: escluso | — |
| Tubi, Kanopy, BBC iPlayer | — | EN | bloccati in Italia: vedi domanda aperta | — |

## 8. Lasciato al costruttore

Struttura del codice, schema del database, formato esatto del catalogo,
tempi d'avvio stimati (misurati in fase 1 sulla chiavetta reale), strategia
di controllo dei link, stile grafico (scuro, leggibile da 3 metri).

## 9. Fasi (indicative)

1. Verifica fonti e deep link sulla chiavetta reale; account e chiavi gratuiti.
2. Redazione notturna minima (TMDB + Internet Archive + lista registi).
3. App: lista, scheda, Da vedere/Già visti, deep link.
4. Lettore interno e download.
5. Altre fonti (YouTube ufficiali, LoC, archivi), affinamento.

## 10. Scelte mie, da controllare

- **Sincronizzazione telefono ↔ TV** di "Da vedere" e "Già visti": un file in
  un Gist privato di GitHub, scritto dall'app con un token personale. Gratuito,
  niente server da mantenere.
- **Serie**: una scheda per serie (non per episodio); la fonte apre la pagina
  della serie sulla piattaforma.
- **Perimetro del catalogo**: entrano i titoli dei generi scelti che risultano
  gratuiti in Italia, più tutto il pubblico dominio dei generi scelti, più
  tutti i film dei registi preferiti (di qualunque genere) se gratuiti.
- **Versione minima Android**: 8.0, che copre praticamente tutte le chiavette
  in commercio.
- **Grafica**: tema scuro, testo grande, nessuna immagine.

## 11. Domande aperte

1. Chiavetta: **Strong "TV Stick", Android TV 14**, patch di sicurezza
   5 giugno 2026, build UKG3.251130.001. Conseguenze per il costruttore:
   l'app punta ad Android 14 (minimo resta 8.0 per il telefono);
   da Android 11 in poi per aprire altre app serve dichiararle nel manifest
   (`<queries>`); l'installazione manuale richiede di autorizzare
   "origini sconosciute" per l'app usata per installare.
2. Repository del catalogo: **privato** (proposta mia, in attesa di conferma).
3. Fonti bloccate in Italia: **escluse** (proposta mia, in attesa di conferma).
4. Lista registi preferiti: in arrivo dall'utente.
