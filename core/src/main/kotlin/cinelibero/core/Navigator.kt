package cinelibero.core

/** Pila delle schermate con una home fissa e la posizione ricordata per ogni lista. */
class Navigator<S>(private val home: S) {
    data class Position(val index: Int, val focusedId: String?)

    private val _stack = mutableListOf(home)
    private val positions = HashMap<S, Position>()
    val stack: List<S> get() = _stack
    val current: S get() = _stack.last()

    fun go(screen: S) { _stack += screen }

    /** Voce del menu: si riparte dall'inizio della sezione, ma la home resta sotto. */
    fun goRoot(screen: S) {
        _stack.clear(); _stack += home
        positions.remove(screen)
        if (screen != home) _stack += screen
    }

    /** @return false se si è già sulla home (Indietro = uscire). */
    fun back(): Boolean {
        if (_stack.size <= 1) return false
        _stack.removeAt(_stack.lastIndex); return true
    }

    fun savePosition(screen: S, index: Int, focusedId: String?) { positions[screen] = Position(index, focusedId) }
    fun position(screen: S): Position? = positions[screen]
    fun clearPosition(screen: S) { positions.remove(screen) }
}

/** "Premi di nuovo Indietro per uscire". */
class ExitGuard(private val windowMs: Long = 2000) {
    private var last = Long.MIN_VALUE / 2
    fun pressed(nowMs: Long): Boolean {
        val exit = nowMs - last <= windowMs
        last = if (exit) Long.MIN_VALUE / 2 else nowMs
        return exit
    }
}
