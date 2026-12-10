package app.cozitopia.ui.docs

import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.em
import app.cozitopia.domain.DocMarkdown
import com.mikepenz.markdown.model.MarkdownAnnotator
import com.mikepenz.markdown.model.markdownAnnotator
import com.mikepenz.markdown.utils.getUnescapedTextInNode
import org.intellij.markdown.MarkdownTokenTypes

val FootnoteStyle = SpanStyle(fontSize = 0.7.em, baselineShift = BaselineShift.Superscript)

val FootnoteAnnotator: MarkdownAnnotator = markdownAnnotator { content, node ->
    if (node.type != MarkdownTokenTypes.TEXT) return@markdownAnnotator false
    val text = node.getUnescapedTextInNode(content)
    val markers = DocMarkdown.FOOTNOTE_MARKER.findAll(text).toList()
    if (markers.isEmpty()) return@markdownAnnotator false
    var start = 0
    markers.forEach { marker ->
        append(text.substring(start, marker.range.first))
        withStyle(FootnoteStyle) { append(marker.groupValues[1]) }
        start = marker.range.last + 1
    }
    append(text.substring(start))
    true
}
