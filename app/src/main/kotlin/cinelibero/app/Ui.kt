package cinelibero.app

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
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
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import cinelibero.core.Texts
import cinelibero.core.Title

private val Bg = Color(0xFF101010)
private val CardBg = Color(0xFF1C1C1C)
private val Accent = Color(0xFFE8B04A)
private val Dim = Color(0xFFB0B0B0)

private data class MenuItem(val icon: String, val label: String, val screen: Screen)

private val MENU = listOf(
    MenuItem("🔍", "Cerca", Screen.Search),
    MenuItem("＋", "Da vedere", Screen.Titles("Da vedere", Section.ToWatch)),
    MenuItem("★", "Con stella", Screen.Titles("Con stella", Section.Starred)),
    MenuItem("▶", "Guarda subito", Screen.Titles("Guarda subito", Section.WatchNow)),
    MenuItem("≡", "Tutti", Screen.Titles("Tutti", Section.All)),
    MenuItem("🎬", "I miei registi", Screen.Names("I miei registi", NameKind.Directors)),
    MenuItem("🎭", "I miei attori", Screen.Names("I miei attori", NameKind.Actors)),
    MenuItem("▦", "Generi", Screen.Names("Generi", NameKind.Genres)),
    MenuItem("◆", "Sezioni", Screen.Names("Sezioni", NameKind.Collections)),
    MenuItem("🗄", "Archivi", Screen.Titles("Archivi (fino al 1970)", Section.Archives)),
    MenuItem("✓", "Già visti", Screen.Titles("Già visti", Section.Seen)),
    MenuItem("⚙", "Impostazioni", Screen.Settings),
)

@Composable
fun CineUi(state: AppState) {
    MaterialTheme(colorScheme = darkColorScheme(primary = Accent, background = Bg, surface = CardBg)) {
        BackHandler(enabled = state.stack.size > 1) { state.back() }
        // safeDrawingPadding: niente sotto l'orologio/batteria in alto né sotto i tasti in basso.
        Box(Modifier.fillMaxSize().background(Bg).safeDrawingPadding()) {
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
    var expanded by remember { mutableStateOf(false) }
    Column(
        Modifier.width(if (expanded) 210.dp else 56.dp).fillMaxSize()
            .background(Color(0xFF0A0A0A)).padding(vertical = 12.dp)
            .onFocusChanged { expanded = it.hasFocus },
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        MENU.forEach { item ->
            var focused by remember { mutableStateOf(false) }
            Row(
                Modifier.fillMaxWidth().height(40.dp)
                    .background(if (focused) Accent.copy(alpha = 0.25f) else Color.Transparent)
                    .onFocusChanged { focused = it.isFocused }
                    .clickable { state.goRoot(item.screen) }
                    .padding(horizontal = 16.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(item.icon, fontSize = 16.sp, color = if (focused) Accent else Color.White)
                if (expanded) {
                    Spacer(Modifier.width(12.dp))
                    Text(item.label, fontSize = 15.sp, color = if (focused) Accent else Color.White, maxLines = 1)
                }
            }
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
                Text("${item.icon} ${item.label}", fontSize = 13.sp, color = Color.White)
            }
        }
    }
}

@Composable
private fun Content(state: AppState, tv: Boolean) {
    when (val screen = state.current) {
        is Screen.Titles -> TitlesScreen(state, screen.label, state.titles(screen.section), tv)
        is Screen.Names -> NamesScreen(state, screen, tv)
        is Screen.Detail -> state.title(screen.id)?.let { DetailScreen(state, it) }
        Screen.Search -> SearchScreen(state, tv)
        Screen.Settings -> SettingsScreen(state)
    }
}

@Composable
private fun Header(text: String, count: Int? = null) {
    Text(
        if (count != null) "$text  ·  $count" else text,
        color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold,
        modifier = Modifier.padding(start = 16.dp, top = 12.dp, bottom = 8.dp),
    )
}

@Composable
private fun TitlesScreen(state: AppState, label: String, titles: List<Title>, tv: Boolean) {
    Column(Modifier.fillMaxSize()) {
        Header(label, titles.size)
        if (titles.isEmpty()) {
            Text(if (state.library == null) state.status else "Nessun titolo qui, per ora.",
                color = Dim, modifier = Modifier.padding(16.dp))
        } else {
            TitleGrid(state, titles, tv)
        }
    }
}

@Composable
private fun TitleGrid(state: AppState, titles: List<Title>, tv: Boolean) {
    val first = remember(titles) { FocusRequester() }
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val rows = (state.density / 2).coerceAtLeast(2)
        val cardHeight = if (tv) (maxHeight - 8.dp * rows) / rows else 150.dp
        LazyVerticalGrid(
            columns = GridCells.Fixed(if (tv) 2 else 1),
            contentPadding = PaddingValues(start = 12.dp, end = 12.dp, bottom = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            itemsIndexed(titles, key = { _, t -> t.id }) { i, t ->
                TitleCard(state, t, cardHeight, if (i == 0) Modifier.focusRequester(first) else Modifier)
            }
        }
    }
    if (tv) LaunchedEffect(titles) { runCatching { first.requestFocus() } }
}

@Composable
private fun TitleCard(state: AppState, t: Title, height: androidx.compose.ui.unit.Dp, extra: Modifier) {
    val catalog = state.library?.catalog ?: return
    var focused by remember { mutableStateOf(false) }
    val seen = state.watchlist.isSeen(t.id)
    Column(
        extra.fillMaxWidth().height(height)
            .background(CardBg, RoundedCornerShape(6.dp))
            .border(2.dp, if (focused) Accent else Color.Transparent, RoundedCornerShape(6.dp))
            .onFocusChanged {
                focused = it.isFocused
                if (it.isFocused) state.warmUp(t)
            }
            .clickable { state.go(Screen.Detail(t.id)) }
            .padding(horizontal = 10.dp, vertical = 6.dp),
    ) {
        Text(
            (if (state.watchlist.isStarred(t.id)) "★ " else "") + t.title.uppercase() + if (seen) "  ✓" else "",
            color = if (focused) Accent else Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold,
            maxLines = 1, overflow = TextOverflow.Ellipsis,
        )
        Small(Texts.infoLine(t), Dim)
        Small(Texts.genresLine(t), Dim)
        if (focused) {
            // Scheda aperta: una riga per fonte, dalla più veloce.
            t.sources.take(3).forEach { Small("▶ " + Texts.sourceLine(it, catalog), Color.White) }
        } else {
            Text(t.subject, color = Color(0xFFDDDDDD), fontSize = 12.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
            Small(Texts.sourcesShort(t, catalog), Accent)
        }
    }
}

@Composable
private fun Small(text: String, color: Color) {
    if (text.isNotBlank()) Text(text, color = color, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
}

@Composable
private fun NamesScreen(state: AppState, screen: Screen.Names, tv: Boolean) {
    val names = state.names(screen.kind)
    val first = remember(names) { FocusRequester() }
    Column(Modifier.fillMaxSize()) {
        Header(screen.label, names.size)
        LazyVerticalGrid(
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
                    modifier = (if (i == 0) Modifier.focusRequester(first) else Modifier).fillMaxWidth(),
                ) { Text("$name  ($count)", color = Color.White, maxLines = 1, overflow = TextOverflow.Ellipsis) }
            }
        }
    }
    if (tv) LaunchedEffect(names) { runCatching { first.requestFocus() } }
}

@Composable
private fun DetailScreen(state: AppState, t: Title) {
    val catalog = state.library?.catalog ?: return
    val first = remember(t.id) { FocusRequester() }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 24.dp), contentPadding = PaddingValues(vertical = 16.dp)) {
        item {
            Text(t.title.uppercase(), color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
            t.originalTitle?.takeIf { it != t.title }?.let { Text(it, color = Dim, fontSize = 14.sp) }
            Spacer(Modifier.height(6.dp))
            Text(Texts.infoLine(t), color = Dim, fontSize = 15.sp)
            Text(Texts.genresLine(t), color = Dim, fontSize = 15.sp)
            Texts.castLine(t).takeIf { it.isNotBlank() }?.let { Text("Con $it", color = Dim, fontSize = 15.sp) }
            Spacer(Modifier.height(8.dp))
            Text(t.subject, color = Color.White, fontSize = 16.sp)
            Spacer(Modifier.height(16.dp))
        }
        items(t.sources.size) { i ->
            val s = t.sources[i]
            Button(
                onClick = { state.open(t, s) },
                modifier = (if (i == 0) Modifier.focusRequester(first) else Modifier).fillMaxWidth().padding(vertical = 3.dp),
                colors = ButtonDefaults.buttonColors(containerColor = CardBg),
            ) { Text("▶  " + Texts.sourceLine(s, catalog), color = Color.White, fontSize = 15.sp) }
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
            Spacer(Modifier.height(12.dp))
            Text(catalog.attribution, color = Color(0xFF707070), fontSize = 11.sp)
        }
    }
    LaunchedEffect(t.id) { runCatching { first.requestFocus() } }
}

@Composable
private fun SearchScreen(state: AppState, tv: Boolean) {
    val results = remember(state.query, state.library) { state.library?.search(state.query).orEmpty() }
    Column(Modifier.fillMaxSize()) {
        OutlinedTextField(
            value = state.query, onValueChange = { state.query = it },
            label = { Text("Titolo, regista o attore") }, singleLine = true,
            modifier = Modifier.fillMaxWidth().padding(12.dp),
        )
        if (state.query.isNotBlank()) {
            Header("Risultati", results.size)
            TitleGrid(state, results, tv)
        }
    }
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
        Text(
            if (catalog != null) "Catalogo del ${catalog.generatedAt.take(10)} · ${catalog.titles.size} titoli"
            else "Catalogo non ancora scaricato",
            color = Dim,
        )
        catalog?.let { Text(it.attribution, color = Dim, fontSize = 12.sp) }
    }
}
