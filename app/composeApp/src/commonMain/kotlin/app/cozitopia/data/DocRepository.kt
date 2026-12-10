package app.cozitopia.data

import app.cozitopia.domain.Doc
import app.cozitopia.domain.DocAsset
import app.cozitopia.domain.DocComment
import app.cozitopia.domain.Location
import io.github.jan.supabase.SupabaseClient
import io.github.jan.supabase.postgrest.from
import io.github.jan.supabase.postgrest.query.Columns
import io.github.jan.supabase.postgrest.query.Order
import io.github.jan.supabase.postgrest.query.filter.TextSearchType
import kotlin.time.Instant

class DocRepository(private val client: SupabaseClient) {
    suspend fun docs(homeId: String): List<Doc> =
        client.from("docs")
            .select(Columns.raw("id, title, summary, lang, locations, tags, author, updated, doc_tags(tag)")) {
                filter { eq("home_id", homeId) }
            }
            .decodeList<DocDto>()
            .map(DocDto::toDomain)

    suspend fun search(homeId: String, tsQuery: String): Set<String> =
        client.from("docs")
            .select(Columns.raw("id")) {
                filter {
                    eq("home_id", homeId)
                    textSearch("search", tsQuery, TextSearchType.NONE, SEARCH_CONFIG)
                }
            }
            .decodeList<DocIdDto>()
            .mapTo(mutableSetOf()) { it.id }

    suspend fun body(docId: String): String =
        client.from("docs")
            .select(Columns.raw("body")) { filter { eq("id", docId) } }
            .decodeSingle<DocBodyDto>()
            .body

    suspend fun assets(docId: String): List<DocAsset> =
        client.from("doc_assets")
            .select(Columns.raw("name, content_type, data_base64")) { filter { eq("doc_id", docId) } }
            .decodeList<DocAssetDto>()
            .map { DocAsset(it.name, it.contentType, it.dataBase64) }

    suspend fun appTags(docId: String): List<String> =
        client.from("doc_tags")
            .select(Columns.raw("tag")) {
                filter { eq("doc_id", docId) }
                order("tag", Order.ASCENDING)
            }
            .decodeList<DocTagDto>()
            .map { it.tag }

    suspend fun comments(docId: String): List<DocComment> =
        client.from("doc_comments")
            .select(Columns.raw("id, author_id, body, status, created_at, profiles(display_name)")) {
                filter { eq("doc_id", docId) }
                order("created_at", Order.ASCENDING)
            }
            .decodeList<DocCommentDto>()
            .map {
                DocComment(it.id, it.authorId, it.profiles?.displayName, it.body, it.status, Instant.parse(it.createdAt))
            }

    suspend fun addTag(docId: String, tag: String) {
        client.from("doc_tags").insert(NewDocTagDto(docId, tag))
    }

    suspend fun removeTag(docId: String, tag: String) {
        client.from("doc_tags").delete {
            filter {
                eq("doc_id", docId)
                eq("tag", tag)
            }
        }
    }

    suspend fun addComment(docId: String, body: String) {
        client.from("doc_comments").insert(NewDocCommentDto(docId, body))
    }

    suspend fun deleteComment(commentId: String) {
        client.from("doc_comments").delete { filter { eq("id", commentId) } }
    }

    private companion object {
        const val SEARCH_CONFIG = "simple"
    }
}

private fun DocDto.toDomain() = Doc(
    id = id,
    title = title,
    summary = summary,
    lang = lang,
    locations = locations.mapNotNull(Location::parse),
    gitTags = tags,
    appTags = docTags.map { it.tag }.sorted(),
    author = author,
    updated = updated,
)
