package cinelibero.core

import java.text.Normalizer

/** Minuscole, senza accenti né punteggiatura: "Volontè" == "volonte". */
fun normalize(text: String?): String {
    val n = Normalizer.normalize(text ?: "", Normalizer.Form.NFKD)
        .replace(Regex("\\p{M}+"), "")
        .lowercase()
    return n.replace(Regex("[^a-z0-9]+"), " ").trim()
}
