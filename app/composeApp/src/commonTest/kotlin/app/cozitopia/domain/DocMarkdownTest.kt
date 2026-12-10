package app.cozitopia.domain

import kotlin.test.Test
import kotlin.test.assertEquals

class DocMarkdownTest {
    @Test
    fun numbersFootnotesInOrderOfFirstUseAndListsSources() {
        val body = """
            |Clean the gutter[^gutter] twice a year[^1]. See the gutter[^gutter] again.
            |
            |[^1]: [Roof guide](https://example.com/roof)
            |[^gutter]: https://example.com/gutter
            |    second line
            |[^unused]: https://example.com/unused
        """.trimMargin()

        val content = DocMarkdown.prepare(body, emptySet())

        assertEquals("Clean the gutter\u00B9 twice a year\u00B2. See the gutter\u00B9 again.\n", content.markdown)
        assertEquals(
            listOf(
                DocSource(1, "https://example.com/gutter second line"),
                DocSource(2, "[Roof guide](https://example.com/roof)"),
                DocSource(3, "https://example.com/unused"),
            ),
            content.sources,
        )
    }

    @Test
    fun replacesRenderedMermaidFencesWithTheirSvgAsset() {
        val body = """
            |# Flow
            |```mermaid
            |graph TD; A-->B
            |```
            |```kotlin
            |val x = list[^1]
            |```
            |```mermaid
            |graph TD; C-->D
            |```
        """.trimMargin()

        val content = DocMarkdown.prepare(body, setOf("mermaid-0.svg"))

        assertEquals(
            """
            |# Flow
            |![Diagram](mermaid-0.svg)
            |```kotlin
            |val x = list[^1]
            |```
            |```mermaid
            |graph TD; C-->D
            |```
            """.trimMargin(),
            content.markdown,
        )
        assertEquals(emptyList(), content.sources)
    }

    @Test
    fun writesSuperscriptNumbers() {
        val numbers = listOf(1, 10, 23).map(DocMarkdown::superscript)

        assertEquals(listOf("\u00B9", "\u00B9\u2070", "\u00B2\u00B3"), numbers)
    }
}
