package app.cozitopia.domain

import kotlin.io.encoding.Base64
import kotlin.time.Instant
import kotlinx.datetime.LocalDate

enum class LocationKind(val prefix: String) { INDOOR("indoor"), OUTDOOR("outdoor") }

data class Location(val kind: LocationKind, val name: String) {
    companion object {
        private val NAME = Regex("^[a-z0-9]+(-[a-z0-9]+)*$")

        fun parse(text: String): Location? {
            val (prefix, name) = text.trim().lowercase().split('/').takeIf { it.size == 2 } ?: return null
            val kind = LocationKind.entries.firstOrNull { it.prefix == prefix } ?: return null
            return if (NAME.matches(name)) Location(kind, name) else null
        }
    }
}

data class Doc(
    val id: String,
    val title: String,
    val summary: String,
    val lang: String,
    val locations: List<Location>,
    val gitTags: List<String>,
    val appTags: List<String>,
    val author: String,
    val updated: LocalDate,
) {
    val tags: List<String> get() = (gitTags + appTags).distinct()
}

enum class CommentStatus { OPEN, RESOLVED }

data class DocComment(
    val id: String,
    val authorId: String,
    val authorName: String?,
    val body: String,
    val status: CommentStatus,
    val createdAt: Instant,
)

data class DocAsset(val name: String, val contentType: String, val dataBase64: String) {
    val isSvg: Boolean get() = contentType == SVG_CONTENT_TYPE

    fun bytes(): ByteArray = Base64.Mime.decode(dataBase64)

    private companion object {
        const val SVG_CONTENT_TYPE = "image/svg+xml"
    }
}

data class DocDetail(
    val doc: Doc,
    val content: DocContent,
    val assets: Map<String, DocAsset>,
    val comments: List<DocComment>,
)

enum class DocGrouping { LOCATION, TAG }

sealed interface DocGroup {
    data class At(val location: Location) : DocGroup

    data object Everywhere : DocGroup

    data class Tagged(val tag: String) : DocGroup

    data object Untagged : DocGroup
}

data class DocSection(val group: DocGroup, val docs: List<Doc>)

object DocLibrary {
    fun sections(docs: List<Doc>, grouping: DocGrouping): List<DocSection> = when (grouping) {
        DocGrouping.LOCATION -> grouped(
            docs,
            { doc -> doc.locations.distinct().map(DocGroup::At) },
            compareBy<DocGroup.At>({ it.location.kind }, { it.location.name }),
            DocGroup.Everywhere,
        )
        DocGrouping.TAG -> grouped(docs, { doc -> doc.tags.map(DocGroup::Tagged) }, compareBy { it.tag }, DocGroup.Untagged)
    }

    fun filter(docs: List<Doc>, tags: Set<String>, matchingIds: Set<String>?): List<Doc> =
        docs.filter { doc -> doc.tags.containsAll(tags) && (matchingIds == null || doc.id in matchingIds) }

    fun allTags(docs: List<Doc>): List<String> = docs.flatMap(Doc::tags).distinct().sorted()

    private fun <G : DocGroup> grouped(
        docs: List<Doc>,
        groupsOf: (Doc) -> List<G>,
        order: Comparator<G>,
        fallback: DocGroup,
    ): List<DocSection> {
        val sorted = docs.sortedBy { it.title.lowercase() }
        val assigned = sorted.flatMap { doc -> groupsOf(doc).map { it to doc } }.groupBy({ it.first }, { it.second })
        val rest = sorted.filter { groupsOf(it).isEmpty() }
        return assigned.entries.sortedWith(compareBy(order) { it.key }).map { DocSection(it.key, it.value) } +
            listOfNotNull(rest.takeIf { it.isNotEmpty() }?.let { DocSection(fallback, it) })
    }
}

enum class TagProblem { INVALID, DUPLICATE, TOO_MANY }

object DocTags {
    const val MAX_TAGS = 10
    private val PATTERN = Regex("^[a-z0-9-]{1,32}$")
    private val WHITESPACE = Regex("\\s+")

    fun normalize(input: String): String = input.trim().lowercase().replace(WHITESPACE, "-")

    fun problem(tag: String, existing: List<String>): TagProblem? = when {
        !PATTERN.matches(tag) -> TagProblem.INVALID
        tag in existing -> TagProblem.DUPLICATE
        existing.distinct().size >= MAX_TAGS -> TagProblem.TOO_MANY
        else -> null
    }
}

object DocSearch {
    fun tsQuery(text: String): String? =
        text.lowercase()
            .map { if (it.isLetterOrDigit()) it else ' ' }
            .joinToString("")
            .split(' ')
            .filter { it.isNotEmpty() }
            .joinToString(" & ") { "$it:*" }
            .ifEmpty { null }
}
