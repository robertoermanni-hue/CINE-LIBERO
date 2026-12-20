package cinelibero.app

import android.app.Activity
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.itemsIndexed
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import kotlinx.coroutines.withContext
import kotlinx.coroutines.Dispatchers
import androidx.compose.runtime.produceState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.Image
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.input.ImeAction
import kotlinx.coroutines.delay
import cinelibero.core.Texts
import cinelibero.core.Title

// Palette "sala cinematografica": nero morbido, oro (cursore), bordeaux (velluto), verde petrolio (fonti).
private val Bg = Color(0xFF0E0E12)
private val BgTop = Color(0xFF16161D)
private val CardBg = Color(0xFF1B1B22)
private val CardBgLow = Color(0xFF15151B)
private val Accent = Color(0xFFE8B04A)
private val Velvet = Color(0xFFB8394A)
private val Petrol = Color(0xFF3FA7A0)
private val Dim = Color(0xFFB4B4BC)
private val CardShape = RoundedCornerShape(12.dp)
private val PillShape = RoundedCornerShape(50)

private data class MenuItem(val icon: String, val label: String, val screen: Screen, val tint: Color? = null)

private val Ochre = Color(0xFFE6D4A8) // il color crema/ocra di regista, anno e minuti
private val StarRed = Color(0xFFE53935)

// Icone a colori (emoji); la stella è rossa.
private val MENU = listOf(
    MenuItem("🔍", "Cerca", Screen.Search),
    MenuItem("⏯️", "Continua a guardare", Screen.Titles("Continua a guardare", Section.Watching)),
    MenuItem("➕", "Da vedere", Screen.Titles("Da vedere", Section.ToWatch)),
    MenuItem("★", "Con stella", Screen.Titles("Con stella", Section.Starred), tint = StarRed),
    MenuItem("▶️", "Guarda subito", Screen.Titles("Guarda subito", Section.WatchNow)),
    MenuItem("🇮🇹", "In italiano", Screen.Titles("In italiano", Section.Italian)),
    MenuItem(FILM_ICON, "Tutti", Screen.Titles("Tutti", Section.All)),
    MenuItem("🎬", "I miei registi", Screen.Names("I miei registi", NameKind.Directors)),
    MenuItem("🎭", "I miei attori", Screen.Names("I miei attori", NameKind.Actors)),
    MenuItem("🏷️", "Generi", Screen.Names("Generi", NameKind.Genres)),
    MenuItem("🗂️", "Sezioni", Screen.Names("Sezioni", NameKind.Collections)),
    MenuItem("🗄️", "Archivi", Screen.Titles("Archivi (fino al 1970)", Section.Archives)),
    MenuItem("✅", "Già visti", Screen.Titles("Già visti", Section.Seen)),
    MenuItem("⚙️", "Impostazioni", Screen.Settings),
)

@Composable
fun CineUi(state: AppState) {
    // Schermata d'avvio "CineLibero · by Roberto Ermanni": cinque secondi, una volta per apertura.
    var splash by remember { mutableStateOf(!state.splashShown) }
    if (splash) {
        // Telefono in verticale: la versione alta della stessa immagine; TV e orizzontale: quella larga.
        BoxWithConstraints(Modifier.fillMaxSize().background(Color(0xFF0B0B0F))) {
            val tall = maxHeight > maxWidth
            Image(painterResource(if (tall) R.drawable.splash_tall else R.drawable.splash),
                contentDescription = "CineLibero by Roberto Ermanni",
                contentScale = if (tall) ContentScale.Crop else ContentScale.Fit, modifier = Modifier.fillMaxSize())
        }
        LaunchedEffect(Unit) { delay(5000); state.splashShown = true; splash = false }
        return
    }
    MaterialTheme(colorScheme = darkColorScheme(primary = Accent, background = Bg, surface = CardBg)) {
        val activity = LocalContext.current as? Activity
        // Indietro: torna alla schermata precedente; dalla home esce solo con due pressioni ravvicinate.
        BackHandler(enabled = true) {
            if (!state.back()) {
                if (state.exitGuard.pressed(System.currentTimeMillis())) activity?.finish()
                else Toast.makeText(activity, "Premi di nuovo Indietro per uscire", Toast.LENGTH_SHORT).show()
            }
        }
        // safeDrawingPadding: niente sotto l'orologio/batteria in alto né sotto i tasti in basso.
        Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(BgTop, Bg))).safeDrawingPadding()) {
            if (state.launcher.isTv) {
                Row(Modifier.fillMaxSize()) {
                    SideMenu(state)
                    Box(Modifier.weight(1f).fillMaxSize()) { Content(state, tv = true) }
                }
            } else {
                Column(Modifier.fillMaxSize()) {
                    TopMenu(state)
                    Box(Modifier.weight(1f).fillMaxWidth()) { Content(state, tv = false) }
                }
            }
            // In basso solo se il catalogo c'è già: altrimenti il messaggio è già al centro dello schermo.
            if (state.status.isNotBlank() && state.library != null) {
                Text(state.status, color = Dim, fontSize = 13.sp,
                    modifier = Modifier.align(Alignment.BottomEnd).padding(12.dp))
            }
        }
    }
}

@Composable
private fun SideMenu(state: AppState) {
    // Aperto con le scritte; si riduce (e si riapre) solo con la prima voce, non da solo.
    val expanded = state.menuOpen
    Column(
        Modifier.width(if (expanded) 240.dp else 72.dp).fillMaxSize()
            .background(Color(0xFF0A0A0A)).verticalScroll(rememberScrollState()).padding(vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        MenuRow(if (expanded) "◀" else "▶", if (expanded) "Riduci il menu" else "", expanded, tint = Dim) { state.toggleMenu() }
        Spacer(Modifier.height(4.dp))
        MENU.forEach { item -> MenuRow(item.icon, item.label, expanded, tint = item.tint) { state.goRoot(item.screen) } }
    }
}

@Composable
private fun MenuRow(icon: String, label: String, expanded: Boolean, tint: Color? = null, onClick: () -> Unit) {
    var focused by remember { mutableStateOf(false) }
    // Selezionata: fondo rosso velluto e scritta bianca, come le etichette dei generi.
    val textColor = if (focused) Color.White else Ochre
    Row(
        Modifier.fillMaxWidth().height(48.dp).padding(horizontal = 6.dp)
            .clip(PillShape)
            .background(if (focused) Velvet.copy(alpha = 0.75f) else Color.Transparent)
            .onFocusChanged { focused = it.isFocused }
            .clickable { onClick() }
            .padding(horizontal = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icon == FILM_ICON) Box(Modifier.width(34.dp), contentAlignment = Alignment.Center) { FilmStrip(28.dp) }
        else Text(icon, fontSize = 24.sp, color = tint ?: Color.White, fontWeight = FontWeight.Bold,
            modifier = Modifier.width(34.dp), textAlign = TextAlign.Center)
        if (expanded && label.isNotBlank()) {
            Spacer(Modifier.width(12.dp))
            Text(label, fontSize = 16.sp, fontWeight = FontWeight.Bold, color = textColor,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun TopMenu(state: AppState) {
    LazyRow(
        Modifier.fillMaxWidth().background(Color(0xFF0A0A0A)).padding(8.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        items(MENU) { item ->
            OutlinedButton(onClick = { state.goRoot(item.screen) }, contentPadding = PaddingValues(horizontal = 10.dp)) {
                Text(item.icon, fontSize = 15.sp, color = item.tint ?: Color.White)
                Text(" " + item.label, fontSize = 13.sp, color = Ochre, fontWeight = FontWeight.Bold)
            }
        }
    }
}

@Composable
private fun Content(state: AppState, tv: Boolean) {
    when (val screen = state.current) {
        is Screen.Titles -> TitlesScreen(state, screen, state.titles(screen.section), tv)
        is Screen.Names -> NamesScreen(state, screen, tv)
        is Screen.Detail -> state.title(screen.id)?.let { DetailScreen(state, it) }
        Screen.Search -> SearchScreen(state, tv)
        Screen.Settings -> SettingsScreen(state)
        Screen.Bench -> BenchScreen(state)
    }
}

@Composable
private fun Header(text: String, count: Int? = null) {
    Row(Modifier.padding(start = 16.dp, top = 12.dp, bottom = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.width(4.dp).height(22.dp).clip(PillShape).background(Accent))
        Spacer(Modifier.width(10.dp))
        Text(text, color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold)
        if (count != null) {
            Spacer(Modifier.width(10.dp))
            Text("$count", color = Bg, fontSize = 12.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.clip(PillShape).background(Accent).padding(horizontal = 8.dp, vertical = 1.dp))
        }
    }
}

@Composable
private fun Pill(text: String, color: Color) {
    Text(text, color = Color.White, fontSize = 11.sp, maxLines = 1,
        modifier = Modifier.clip(PillShape).background(color.copy(alpha = 0.30f)).padding(horizontal = 7.dp, vertical = 1.dp))
}

@Composable
private fun TitlesScreen(state: AppState, screen: Screen.Titles, titles: List<Title>, tv: Boolean) {
    Column(Modifier.fillMaxSize()) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Header(screen.label, titles.size)
            Spacer(Modifier.weight(1f))
            if (screen.section == Section.Watching) {
                if (titles.isNotEmpty()) SmallAction("✕ Svuota l'elenco") { state.clearWatching() }
            } else UnderstoodToggle(state)
        }
        if (screen.section == Section.Watching && titles.isNotEmpty())
            Text("Per togliere un solo film: aprilo e premi «✕ Togli da Continua a guardare». Quando lo segni come Visto esce da solo.",
                color = Dim, fontSize = 12.sp, modifier = Modifier.padding(start = 16.dp, bottom = 6.dp))
        if (titles.isEmpty()) {
            Text(if (state.library == null) state.status
                 else if (state.onlyUnderstood) "Nessun titolo che capisci qui: spegni il filtro «Lo capisco»." else "Nessun titolo qui, per ora.",
                color = Dim, modifier = Modifier.padding(16.dp))
        } else {
            TitleGrid(state, screen, titles, tv)
        }
    }
}

@Composable
private fun TitleGrid(state: AppState, screen: Screen, titles: List<Title>, tv: Boolean, autoFocus: Boolean = true) {
    // Lo stato di scorrimento vive in AppState: tornando dal dettaglio (o da un'altra app)
    // la lista è dov'era e il cursore torna sulla scheda da cui eri partito.
    val gridState = state.gridState(screen)
    val savedId = state.savedFocus(screen)
    val targetIndex = titles.indexOfFirst { it.id == savedId }.takeIf { it >= 0 } ?: 0
    val target = remember(screen) { FocusRequester() } // chiave stabile: l'elenco può essere ricreato a ogni aggiornamento
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val rows = (state.density / 2).coerceAtLeast(2)
        val cardHeight = if (tv) (maxHeight - 8.dp * rows) / rows else 190.dp
        LazyVerticalGrid(
            state = gridState,
            columns = GridCells.Fixed(if (tv) 2 else 1),
            contentPadding = PaddingValues(start = 12.dp, end = 12.dp, bottom = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            itemsIndexed(titles, key = { _, t -> t.id }) { i, t ->
                TitleCard(state, t, cardHeight,
                    if (i == targetIndex) Modifier.focusRequester(target) else Modifier,
                    onFocused = { state.savePosition(screen, i, t.id) })
            }
        }
    }
    if (tv && autoFocus) LaunchedEffect(screen, titles.size) {
        if (gridState.firstVisibleItemIndex > targetIndex ||
            gridState.layoutInfo.visibleItemsInfo.none { it.index == targetIndex }) {
            gridState.scrollToItem(targetIndex)
        }
        delay(50) // un frame per comporre la scheda prima di darle il cursore
        runCatching { target.requestFocus() }
    }
}

@Composable
private fun TitleCard(state: AppState, t: Title, height: androidx.compose.ui.unit.Dp, extra: Modifier,
                      onFocused: () -> Unit = {}) {
    val catalog = state.library?.catalog ?: return
    var focused by remember { mutableStateOf(false) }
    val seen = state.watchlist.isSeen(t.id)
    Column(
        extra.fillMaxWidth().height(height)
            .graphicsLayer { val k = if (focused) 1.03f else 1f; scaleX = k; scaleY = k }
            .shadow(if (focused) 14.dp else 3.dp, CardShape, ambientColor = Accent, spotColor = if (focused) Accent else Color.Black)
            .background(Brush.verticalGradient(if (focused) listOf(Color(0xFF3A1C24), CardBgLow) else listOf(CardBg, CardBgLow)), CardShape)
            .border(if (focused) 2.dp else 1.dp, if (focused) Accent else Color.White.copy(alpha = 0.06f), CardShape)
            .onFocusChanged {
                focused = it.isFocused
                if (it.isFocused) { state.warmUp(t); onFocused() }
            }
            .clickable { state.go(Screen.Detail(t.id)) }
            .padding(horizontal = 10.dp, vertical = 6.dp),
    ) {
        Text(
            t.title.uppercase() + if (seen) "  ✓" else "",
            color = if (focused) Accent else Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold,
            maxLines = 1, overflow = TextOverflow.Ellipsis,
        )
        Texts.originalTitle(t)?.let {
            Text(it, color = Dim, fontSize = 11.sp, fontStyle = FontStyle.Italic, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
        // regista · paese anno · minuti
        Small(Texts.infoLine(t), Ochre)
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp), modifier = Modifier.padding(vertical = 2.dp)) {
            if (state.watchlist.isStarred(t.id)) Pill("★", Accent)
            Texts.genresLine(t).split(" · ").take(3).forEach { Pill(it, Velvet) }
        }
        // lingua: oro se si segue in italiano, altrimenti grigio
        Texts.langLine(t).takeIf { it.isNotBlank() }?.let { LangLine(t, it, 12) }
        if (focused) {
            // Scheda selezionata: una riga per fonte, dalla più veloce.
            t.sources.take(3).forEach { Small("▶ " + Texts.sourceLine(it, catalog), Petrol) }
        } else {
            // la trama riempie lo spazio che resta, le fonti stanno in fondo
            Text(t.subject, color = Color(0xFFDDDDE2), fontSize = 12.sp, overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f, fill = false))
            Small(Texts.sourcesShort(t, catalog), Petrol)
        }
    }
}

private const val FILM_ICON = "@pellicola"

/** Pezzo di pellicola: striscia color ambra con le forature bianche sopra e sotto e due fotogrammi azzurri. */
@Composable
private fun FilmStrip(size: androidx.compose.ui.unit.Dp) {
    androidx.compose.foundation.Canvas(Modifier.size(size)) {
        val w = this.size.width
        val h = this.size.height
        val top = h * 0.18f
        val bandH = h * 0.64f
        val corner = androidx.compose.ui.geometry.CornerRadius(w * 0.06f)
        drawRoundRect(Color(0xFFE8A33D), topLeft = androidx.compose.ui.geometry.Offset(0f, top),
            size = androidx.compose.ui.geometry.Size(w, bandH), cornerRadius = corner)
        val hole = w * 0.11f
        for (i in 0 until 4) {
            val x = w * (0.08f + i * 0.235f)
            for (y in listOf(top + bandH * 0.07f, top + bandH * 0.93f - hole))
                drawRoundRect(Color(0xFF1A1A1A), topLeft = androidx.compose.ui.geometry.Offset(x, y),
                    size = androidx.compose.ui.geometry.Size(hole, hole), cornerRadius = androidx.compose.ui.geometry.CornerRadius(hole * 0.25f))
        }
        val frameTop = top + bandH * 0.30f
        val frameH = bandH * 0.40f
        for (x in listOf(w * 0.07f, w * 0.53f))
            drawRect(Color(0xFF8FD3FF), topLeft = androidx.compose.ui.geometry.Offset(x, frameTop),
                size = androidx.compose.ui.geometry.Size(w * 0.40f, frameH))
    }
}

/** Colore della testina per lingua: italiano azzurro, inglese verde, francese rosso, spagnolo bianco… */
private val LANG_COLORS = mapOf(
    "it" to Color(0xFF4FA3E8), "en" to Color(0xFF43B649), "fr" to Color(0xFFE53935), "es" to Color.White,
    "de" to Color(0xFFFFB300), "ja" to Color(0xFFFF6FA8), "ru" to Color(0xFF9C6ADE), "zh" to Color(0xFFFF7A1A),
    "cn" to Color(0xFFFF7A1A), "pt" to Color(0xFF26A69A), "ko" to Color(0xFF7986CB), "sv" to Color(0xFF64B5F6),
    "hi" to Color(0xFFFF9E40), "bn" to Color(0xFFFF9E40), "pl" to Color(0xFFEF9A9A), "ar" to Color(0xFF66BB6A),
)

@Composable
private fun LangLine(t: Title, text: String, size: Int) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        SpeakerHead(LANG_COLORS[Texts.langCode(t)] ?: Dim, (size + 3).dp)
        Spacer(Modifier.width(5.dp))
        Text(text, color = Accent, fontSize = size.sp, fontWeight = FontWeight.SemiBold,
            maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Testina che parla: testa, spalle e due onde sonore, disegnate nel colore della lingua. */
@Composable
private fun SpeakerHead(color: Color, size: androidx.compose.ui.unit.Dp) {
    androidx.compose.foundation.Canvas(Modifier.size(size)) {
        val w = this.size.width
        val h = this.size.height
        drawCircle(color, radius = w * 0.18f, center = androidx.compose.ui.geometry.Offset(w * 0.36f, h * 0.33f))
        drawArc(color, startAngle = 180f, sweepAngle = 180f, useCenter = true,
            topLeft = androidx.compose.ui.geometry.Offset(w * 0.06f, h * 0.58f),
            size = androidx.compose.ui.geometry.Size(w * 0.60f, h * 0.70f))
        val stroke = androidx.compose.ui.graphics.drawscope.Stroke(width = w * 0.08f)
        for ((i, r) in listOf(0.16f, 0.30f).withIndex()) {
            drawArc(color.copy(alpha = 1f - i * 0.35f), startAngle = -40f, sweepAngle = 80f, useCenter = false,
                topLeft = androidx.compose.ui.geometry.Offset(w * 0.58f - w * r, h * 0.33f - w * r),
                size = androidx.compose.ui.geometry.Size(2 * w * r, 2 * w * r), style = stroke)
        }
    }
}

/** Pulsantino a pillola in alto a destra (es. "Svuota l'elenco"). */
@Composable
private fun SmallAction(text: String, onClick: () -> Unit) {
    var focused by remember { mutableStateOf(false) }
    Text(text, color = if (focused) Color.White else Ochre, fontSize = 14.sp, fontWeight = FontWeight.Bold,
        modifier = Modifier.padding(end = 16.dp, top = 8.dp).clip(PillShape)
            .background(if (focused) Velvet.copy(alpha = 0.75f) else Color.White.copy(alpha = 0.06f))
            .onFocusChanged { focused = it.isFocused }
            .clickable { onClick() }
            .padding(horizontal = 12.dp, vertical = 5.dp))
}

@Composable
private fun UnderstoodToggle(state: AppState) {
    var focused by remember { mutableStateOf(false) }
    val on = state.onlyUnderstood
    Text(
        (if (on) "✓ " else "○ ") + "Lo capisco",
        color = if (focused || on) Color.White else Ochre, fontSize = 14.sp, fontWeight = FontWeight.Bold,
        modifier = Modifier.padding(end = 16.dp, top = 8.dp).clip(PillShape)
            .background(if (focused) Velvet.copy(alpha = 0.75f) else if (on) Petrol.copy(alpha = 0.45f) else Color.White.copy(alpha = 0.06f))
            .onFocusChanged { focused = it.isFocused }
            .clickable { state.toggleUnderstood() }
            .padding(horizontal = 12.dp, vertical = 5.dp),
    )
}

@Composable
private fun Small(text: String, color: Color) {
    if (text.isNotBlank()) Text(text, color = color, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
}

@Composable
private fun NamesScreen(state: AppState, screen: Screen.Names, tv: Boolean) {
    val names = state.names(screen.kind)
    val gridState = state.gridState(screen)
    val savedName = state.savedFocus(screen)
    val targetIndex = names.indexOfFirst { it.first == savedName }.takeIf { it >= 0 } ?: 0
    val first = remember(screen) { FocusRequester() }
    Column(Modifier.fillMaxSize()) {
        Header(screen.label, names.size)
        LazyVerticalGrid(
            state = gridState,
            columns = GridCells.Fixed(if (tv) 3 else 1),
            contentPadding = PaddingValues(12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            itemsIndexed(names, key = { _, n -> n.first }) { i, (name, count) ->
                val section = when (screen.kind) {
                    NameKind.Directors -> Section.Director(name)
                    NameKind.Actors -> Section.Actor(name)
                    NameKind.Genres -> Section.Genre(name)
                    NameKind.Collections -> Section.Collection(name)
                }
                OutlinedButton(
                    onClick = { state.go(Screen.Titles(name, section)) },
                    modifier = (if (i == targetIndex) Modifier.focusRequester(first) else Modifier).fillMaxWidth()
                        .onFocusChanged { if (it.isFocused) state.savePosition(screen, i, name) },
                ) { Text("$name  ($count)", color = Color.White, maxLines = 1, overflow = TextOverflow.Ellipsis) }
            }
        }
    }
    if (tv) LaunchedEffect(screen, names.size) {
        if (gridState.layoutInfo.visibleItemsInfo.none { it.index == targetIndex }) gridState.scrollToItem(targetIndex)
        delay(50)
        runCatching { first.requestFocus() }
    }
}

@Composable
private fun DetailScreen(state: AppState, t: Title) {
    val catalog = state.library?.catalog ?: return
    val first = remember(t.id) { FocusRequester() }
    val context = LocalContext.current
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 24.dp), contentPadding = PaddingValues(vertical = 16.dp)) {
        item {
            Text(t.title.uppercase(), color = Accent, fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Texts.originalTitle(t)?.let { Text(it, color = Dim, fontSize = 14.sp, fontStyle = FontStyle.Italic) }
            Spacer(Modifier.height(6.dp))
            Text(Texts.infoLine(t), color = Dim, fontSize = 15.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.padding(vertical = 4.dp)) {
                Texts.genresLine(t).split(" · ").forEach { Pill(it, Velvet) }
            }
            Texts.castLine(t).takeIf { it.isNotBlank() }?.let { Text("Con $it", color = Dim, fontSize = 15.sp) }
            Texts.langLine(t).takeIf { it.isNotBlank() }?.let { LangLine(t, it, 15) }
            Spacer(Modifier.height(8.dp))
            Text(t.subject, color = Color.White, fontSize = 16.sp)
            Spacer(Modifier.height(16.dp))
        }
        items(t.sources.size) { i ->
            val s = t.sources[i]
            Button(
                onClick = { state.open(t, s, context) },
                modifier = (if (i == 0) Modifier.focusRequester(first) else Modifier).fillMaxWidth().padding(vertical = 3.dp),
                shape = RoundedCornerShape(10.dp),
                colors = ButtonDefaults.buttonColors(containerColor = Petrol.copy(alpha = 0.22f)),
            ) { Text("▶  " + Texts.sourceLine(s, catalog), color = Color.White, fontSize = 15.sp) }
        }
        if (t.sources.any { it.platform == "rakuten" }) item {
            // Rakuten rimasto acceso in memoria può mostrare l'immagine tagliata: ripartendo da spento è intera.
            OutlinedButton(onClick = { state.launcher.openAppSettings(catalog.platforms["rakuten"]?.androidPackage, context) },
                modifier = Modifier.padding(top = 6.dp)) {
                Text("↻ Immagine tagliata su Rakuten? Chiudi Rakuten (Forza interruzione), poi torna qui", fontSize = 12.sp, color = Ochre)
            }
        }
        item {
            Spacer(Modifier.height(16.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                val w = state.watchlist
                if (!w.isStarred(t.id)) OutlinedButton(onClick = { state.star(t.id) }) { Text("☆ Metti la stella") }
                else OutlinedButton(onClick = { state.unstar(t.id) }) { Text("★ Togli la stella") }
                if (!w.isToWatch(t.id)) OutlinedButton(onClick = { state.addToWatch(t.id) }) { Text("＋ Da vedere") }
                else OutlinedButton(onClick = { state.removeToWatch(t.id) }) { Text("Togli da Da vedere") }
                if (!w.isSeen(t.id)) OutlinedButton(onClick = { state.markSeen(t.id) }) { Text("✓ Visto") }
                else OutlinedButton(onClick = { state.unsee(t.id) }) { Text("Non visto") }
            }
            if (state.watchlist.isWatching(t.id)) OutlinedButton(onClick = { state.stopWatching(t.id) },
                modifier = Modifier.padding(top = 8.dp)) { Text("✕ Togli da Continua a guardare") }
            Spacer(Modifier.height(12.dp))
            Text(catalog.attribution, color = Color(0xFF707070), fontSize = 11.sp)
        }
    }
    LaunchedEffect(t.id) { runCatching { first.requestFocus() } }
}

@Composable
private fun SearchScreen(state: AppState, tv: Boolean) {
    // La ricerca gira fuori dal filo dell'interfaccia: con una lettera sola i risultati sono migliaia
    // e la TV non deve bloccarsi (Android chiude le app che non rispondono).
    val results by produceState(emptyList<Title>(), state.query, state.library) {
        value = withContext(Dispatchers.Default) {
            runCatching { state.library?.search(state.query).orEmpty() }.getOrDefault(emptyList())
        }
    }
    val field = remember { FocusRequester() }
    val keyboard = LocalSoftwareKeyboardController.current
    Column(Modifier.fillMaxSize()) {
        OutlinedTextField(
            value = state.query, onValueChange = { state.updateQuery(it) },
            label = { Text("Titolo, regista o attore") }, singleLine = true,
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { keyboard?.hide() }),
            modifier = Modifier.fillMaxWidth().padding(12.dp).focusRequester(field),
        )
        if (state.query.isNotBlank()) {
            Header("Risultati", results.size)
            // autoFocus = false: mentre scrivi il cursore resta nella casella;
            // ai risultati ci scendi tu con la freccia ▼.
            TitleGrid(state, Screen.Search, results, tv, autoFocus = state.savedFocus(Screen.Search) != null)
        }
    }
    LaunchedEffect(Unit) { if (state.savedFocus(Screen.Search) == null) runCatching { field.requestFocus() } }
}

@Composable
private fun SettingsScreen(state: AppState) {
    val catalog = state.library?.catalog
    Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Header("Impostazioni")
        Text("Schede per schermata (TV)", color = Color.White)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf(6, 8, 10).forEach { d ->
                if (d == state.density) Button(onClick = {}) { Text("$d") }
                else OutlinedButton(onClick = { state.setDensityValue(d) }) { Text("$d") }
            }
        }
        OutlinedButton(onClick = { state.refresh() }) { Text("Aggiorna il catalogo adesso") }
        OutlinedButton(onClick = { state.go(Screen.Bench) }) { Text("Banco di prova piattaforme") }
        OutlinedButton(onClick = { state.setShowHowValue(!state.showHow) }) {
            Text(if (state.showHow) "Mostra come si apre: ACCESO" else "Mostra come si apre: spento")
        }
        Text(
            if (catalog != null) "Catalogo del ${catalog.generatedAt.take(10)} · ${catalog.titles.size} titoli"
            else "Catalogo non ancora scaricato",
            color = Dim,
        )
        catalog?.let { Text(it.attribution, color = Dim, fontSize = 12.sp) }
        Text("CineLibero versione ${BuildConfig.VERSION_NAME}", color = Dim, fontSize = 12.sp)
    }
}


/** Banco di prova: per ogni piattaforma prova uno per uno i metodi di apertura. ✓ = la TV lo accetta. */
@Composable
private fun BenchScreen(state: AppState) {
    val context = LocalContext.current
    val rows = remember(state.library) { state.benchRows() }
    val pkgs = remember { state.launcher.platformPackages() }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 20.dp), contentPadding = PaddingValues(vertical = 12.dp)) {
        item {
            Header("Banco di prova")
            Text("Premi i pulsanti uno alla volta: guarda se si apre il FILM giusto, a schermo intero e centrato. " +
                "Poi torna qui con Indietro. Alla fine manda una foto di questa pagina con i risultati.",
                color = Dim, fontSize = 13.sp)
            Spacer(Modifier.height(6.dp))
            Text("App trovate sulla TV: " + (pkgs.joinToString("  ·  ").ifBlank { "nessuna" }), color = Dim, fontSize = 11.sp)
            Text("CineLibero ${BuildConfig.VERSION_NAME}", color = Dim, fontSize = 11.sp)
        }
        items(rows.size) { i ->
            val r = rows[i]
            Column(Modifier.fillMaxWidth().padding(vertical = 8.dp).background(CardBg, CardShape).padding(10.dp)) {
                Text("${r.name}  ·  app: ${r.pkg ?: "NON INSTALLATA"}", color = Accent, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                Text("Film di prova: ${r.title?.title ?: "nessuno"}", color = Color.White, fontSize = 13.sp)
                LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.padding(top = 6.dp)) {
                    items(r.variants.size) { n ->
                        val (key, step, ok) = r.variants[n]
                        OutlinedButton(onClick = { state.tryVariant(r, step, context) },
                            contentPadding = PaddingValues(horizontal = 8.dp)) {
                            Text("${n + 1} ${if (ok) "✓" else "✗"} $key", fontSize = 11.sp, color = if (ok) Color.White else Dim)
                        }
                    }
                }
            }
        }
    }
}
