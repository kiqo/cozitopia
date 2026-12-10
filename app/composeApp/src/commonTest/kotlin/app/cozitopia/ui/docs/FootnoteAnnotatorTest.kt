package app.cozitopia.ui.docs

import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.TextStyle
import app.cozitopia.domain.DocMarkdown
import com.mikepenz.markdown.annotator.DefaultAnnotatorSettings
import com.mikepenz.markdown.annotator.buildMarkdownAnnotatedString
import kotlin.test.Test
import kotlin.test.assertEquals

class FootnoteAnnotatorTest {
    @Test
    fun drawsFootnoteNumbersAsSmallRaisedDigits() {
        val markdown = "Ask a roofer (WKO Firmen A-Z${DocMarkdown.footnote(6)}) or the installer.${DocMarkdown.footnote(12)}"
        val style = TextStyle()
        val settings = DefaultAnnotatorSettings(
            linkTextSpanStyle = TextLinkStyles(),
            codeSpanStyle = style.toSpanStyle(),
            annotator = FootnoteAnnotator,
            highlightSpanStyle = style.toSpanStyle(),
            referenceLinkHandler = null,
            linkInteractionListener = null,
        )

        val text = markdown.buildMarkdownAnnotatedString(style, settings)

        assertEquals("Ask a roofer (WKO Firmen A-Z6) or the installer.12", text.text)
        assertEquals(
            listOf("6", "12"),
            text.spanStyles.filter { it.item == FootnoteStyle }.map { text.text.substring(it.start, it.end) },
        )
    }
}
