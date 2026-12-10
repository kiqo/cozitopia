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

        assertEquals(
            "Clean the gutter${DocMarkdown.footnote(1)} twice a year${DocMarkdown.footnote(2)}. See the gutter${DocMarkdown.footnote(1)} again.\n",
            content.markdown,
        )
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
    fun replacesRenderedMermaidFencesWithTheirPngAsset() {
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

        val content = DocMarkdown.prepare(body, setOf("mermaid-0.png"))

        assertEquals(
            """
            |# Flow
            |![Diagram](mermaid-0.png)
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

}
