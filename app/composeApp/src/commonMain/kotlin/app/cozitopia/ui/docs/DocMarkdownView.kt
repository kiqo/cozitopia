package app.cozitopia.ui.docs

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.painter.Painter
import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.style.TextDecoration
import app.cozitopia.domain.DocAsset
import app.cozitopia.domain.DocSource
import coil3.ImageLoader
import coil3.compose.AsyncImagePainter
import coil3.compose.LocalPlatformContext
import coil3.compose.rememberAsyncImagePainter
import coil3.request.ImageRequest
import coil3.svg.SvgDecoder
import com.mikepenz.markdown.m3.Markdown
import com.mikepenz.markdown.m3.markdownColor
import com.mikepenz.markdown.m3.markdownTypography
import com.mikepenz.markdown.model.ImageData
import com.mikepenz.markdown.model.ImageTransformer
import com.mikepenz.markdown.model.MarkdownTypography

@Composable
fun DocMarkdownView(markdown: String, assets: Map<String, DocAsset>, modifier: Modifier = Modifier) {
    Markdown(
        content = markdown,
        colors = docColors(),
        typography = docTypography(small = false),
        modifier = modifier.fillMaxWidth(),
        imageTransformer = rememberDocAssetImages(assets),
    )
}

@Composable
fun DocSourcesView(sources: List<DocSource>, modifier: Modifier = Modifier) {
    Markdown(
        content = remember(sources) { sources.joinToString("\n") { "${it.number}. ${it.text}" } },
        colors = docColors(),
        typography = docTypography(small = true),
        modifier = modifier.fillMaxWidth(),
    )
}

@Composable
private fun docColors() = markdownColor(
    text = MaterialTheme.colorScheme.onSurface,
    codeBackground = MaterialTheme.colorScheme.surfaceContainer,
    tableBackground = MaterialTheme.colorScheme.surfaceContainerLow,
)

@Composable
private fun docTypography(small: Boolean): MarkdownTypography {
    val type = MaterialTheme.typography
    val body = if (small) type.bodySmall else type.bodyLarge
    return markdownTypography(
        h1 = type.headlineMedium,
        h2 = type.headlineSmall,
        h3 = type.titleLarge,
        h4 = type.titleMedium,
        h5 = type.titleSmall,
        h6 = type.labelLarge,
        text = body,
        code = type.bodyMedium.copy(fontFamily = FontFamily.Monospace),
        quote = type.bodyMedium.copy(fontStyle = FontStyle.Italic),
        paragraph = body,
        ordered = body,
        bullet = body,
        list = body,
        table = type.bodyMedium,
        textLink = TextLinkStyles(
            body.copy(color = MaterialTheme.colorScheme.primary, textDecoration = TextDecoration.Underline).toSpanStyle(),
        ),
    )
}

@Composable
private fun rememberDocAssetImages(assets: Map<String, DocAsset>): ImageTransformer {
    val context = LocalPlatformContext.current
    val loader = remember(context) { ImageLoader.Builder(context).components { add(SvgDecoder.Factory()) }.build() }
    return remember(assets, loader) { DocAssetImages(assets, loader) }
}

private class DocAssetImages(private val assets: Map<String, DocAsset>, private val loader: ImageLoader) : ImageTransformer {
    @Composable
    override fun transform(link: String): ImageData? {
        val asset = assets[link] ?: return null
        val context = LocalPlatformContext.current
        val bytes = remember(asset) { asset.bytesOrNull() } ?: return null
        val request = remember(bytes, context) {
            ImageRequest.Builder(context).data(bytes).size(coil3.size.Size.ORIGINAL).build()
        }
        return ImageData(rememberAsyncImagePainter(request, loader), modifier = Modifier.fillMaxWidth(), contentDescription = null)
    }

    @Composable
    override fun intrinsicSize(painter: Painter): Size {
        var size by remember(painter) { mutableStateOf(painter.intrinsicSize) }
        if (painter is AsyncImagePainter) {
            val state by painter.state.collectAsState()
            state.painter?.intrinsicSize?.let { size = it }
        }
        return size
    }
}

private fun DocAsset.bytesOrNull(): ByteArray? =
    try {
        bytes()
    } catch (failure: IllegalArgumentException) {
        null
    }
