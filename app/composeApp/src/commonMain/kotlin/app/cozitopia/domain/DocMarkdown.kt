package app.cozitopia.domain

data class DocSource(val number: Int, val text: String)

data class DocContent(val markdown: String, val sources: List<DocSource>)

object DocMarkdown {
    private const val MERMAID = "mermaid"
    private const val MAX_INDENT = 3
    private const val FOOTNOTE_START = '\uE000'
    private const val FOOTNOTE_END = '\uE001'
    val FOOTNOTE_MARKER = Regex("$FOOTNOTE_START(\\d+)$FOOTNOTE_END")
    private val FENCE_OPEN = Regex("^( {0,3})(`{3,}|~{3,})\\s*([^\\s`]*).*$")
    private val DEFINITION = Regex("^ {0,3}\\[\\^([^\\]\\s]+)\\]:\\s?(.*)$")
    private val MARKER = Regex("\\[\\^([^\\]\\s]+)\\]")

    fun mermaidAssetName(index: Int): String = "$MERMAID-$index.png"

    fun footnote(number: Int): String = "$FOOTNOTE_START$number$FOOTNOTE_END"

    fun prepare(body: String, assetNames: Set<String>): DocContent {
        val blocks = Blocks(assetNames)
        body.lines().forEach(blocks::accept)
        blocks.finish()
        val numbers = LinkedHashMap<String, Int>()
        val markdown = blocks.lines.joinToString("\n") { line ->
            if (line.code) {
                line.text
            } else {
                MARKER.replace(line.text) { match ->
                    val label = match.groupValues[1]
                    if (label in blocks.definitions) {
                        footnote(numbers.getOrPut(label) { numbers.size + 1 })
                    } else {
                        match.value
                    }
                }
            }
        }
        blocks.definitions.keys.forEach { numbers.getOrPut(it) { numbers.size + 1 } }
        val sources = numbers.map { (label, number) -> DocSource(number, blocks.definitions.getValue(label).trim()) }
        return DocContent(markdown, sources)
    }

    private class Line(val text: String, val code: Boolean)

    private class Fence(val indent: String, val marker: String, val mermaid: Boolean) {
        val original = mutableListOf<String>()

        fun closes(line: String): Boolean {
            val trimmed = line.trim()
            return line.length - line.trimStart().length <= MAX_INDENT &&
                trimmed.length >= marker.length &&
                trimmed.all { it == marker.first() }
        }
    }

    private class Blocks(private val assetNames: Set<String>) {
        val lines = mutableListOf<Line>()
        val definitions = LinkedHashMap<String, String>()
        private var fence: Fence? = null
        private var definition: String? = null
        private var mermaidCount = 0

        fun accept(line: String) {
            val open = fence
            val current = definition
            val opening = FENCE_OPEN.matchEntire(line)
            val defined = DEFINITION.matchEntire(line)
            when {
                open != null -> continueFence(open, line)
                opening != null -> openFence(opening.groupValues, line)
                defined != null -> define(defined.groupValues[1], defined.groupValues[2])
                current != null && line.isNotBlank() && line.first().isWhitespace() ->
                    definitions[current] = "${definitions.getValue(current)} ${line.trim()}"
                line.isBlank() -> lines += Line(line, code = false)
                else -> {
                    definition = null
                    lines += Line(line, code = false)
                }
            }
        }

        private fun define(label: String, text: String) {
            definition = label.takeUnless { it in definitions }
            definitions.getOrPut(label) { text }
        }

        fun finish() {
            fence?.let { lines += it.original.map { text -> Line(text, code = true) } }
            fence = null
        }

        private fun openFence(groups: List<String>, line: String) {
            definition = null
            val started = Fence(groups[1], groups[2], groups[3].equals(MERMAID, ignoreCase = true))
            started.original += line
            if (!started.mermaid) lines += Line(line, code = true)
            fence = started
        }

        private fun continueFence(open: Fence, line: String) {
            open.original += line
            if (!open.mermaid) lines += Line(line, code = true)
            if (!open.closes(line)) return
            fence = null
            if (!open.mermaid) return
            val name = mermaidAssetName(mermaidCount++)
            if (name in assetNames) {
                lines += Line("${open.indent}![Diagram]($name)", code = true)
            } else {
                lines += open.original.map { Line(it, code = true) }
            }
        }
    }
}
