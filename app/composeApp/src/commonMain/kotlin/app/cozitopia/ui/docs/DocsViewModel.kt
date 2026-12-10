package app.cozitopia.ui.docs

import app.cozitopia.data.AppError
import app.cozitopia.data.DocRepository
import app.cozitopia.data.ErrorBus
import app.cozitopia.domain.Doc
import app.cozitopia.domain.DocDetail
import app.cozitopia.domain.DocGrouping
import app.cozitopia.domain.DocLibrary
import app.cozitopia.domain.DocMarkdown
import app.cozitopia.domain.DocSearch
import app.cozitopia.domain.DocSection
import app.cozitopia.domain.DocTags
import app.cozitopia.domain.TagProblem
import app.cozitopia.i18n.StringKey
import app.cozitopia.ui.ScreenViewModel
import kotlinx.coroutines.Job
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update

data class DocsState(
    val docs: List<Doc> = emptyList(),
    val loaded: Boolean = false,
    val grouping: DocGrouping = DocGrouping.LOCATION,
    val selectedTags: Set<String> = emptySet(),
    val query: String = "",
    val matchingIds: Set<String>? = null,
    val openDocId: String? = null,
    val detail: DocDetail? = null,
) {
    val allTags: List<String> get() = (DocLibrary.allTags(docs) + selectedTags).distinct().sorted()

    val sections: List<DocSection>
        get() = DocLibrary.sections(DocLibrary.filter(docs, selectedTags, matchingIds), grouping)
}

class DocsViewModel(
    private val homeId: String,
    private val repository: DocRepository,
    errors: ErrorBus,
) : ScreenViewModel(errors) {
    private val mutableState = MutableStateFlow(DocsState())
    val state: StateFlow<DocsState> = mutableState
    private var searchJob: Job? = null

    fun refresh() = launchCatching {
        val docs = repository.docs(homeId)
        mutableState.update { it.copy(docs = docs, loaded = true) }
        mutableState.value.openDocId?.let { loadDetail(it) }
    }

    fun groupBy(grouping: DocGrouping) = mutableState.update { it.copy(grouping = grouping) }

    fun toggleTag(tag: String) = mutableState.update {
        it.copy(selectedTags = if (tag in it.selectedTags) it.selectedTags - tag else it.selectedTags + tag)
    }

    fun search(query: String) {
        mutableState.update { it.copy(query = query) }
        searchJob?.cancel()
        val tsQuery = DocSearch.tsQuery(query)
        if (tsQuery == null) {
            mutableState.update { it.copy(matchingIds = null) }
            return
        }
        searchJob = launchCatching {
            delay(SEARCH_DELAY_MS)
            val ids = repository.search(homeId, tsQuery)
            mutableState.update { it.copy(matchingIds = ids) }
        }
    }

    fun open(docId: String) {
        mutableState.update { it.copy(openDocId = docId, detail = null) }
        launchCatching { loadDetail(docId) }
    }

    fun close() = mutableState.update { it.copy(openDocId = null, detail = null) }

    fun addTag(input: String): Boolean {
        val doc = mutableState.value.detail?.doc ?: return false
        val tag = DocTags.normalize(input)
        val problem = DocTags.problem(tag, doc.tags)
        if (problem != null) {
            errors.report(AppError.Known(problem.key()))
            return false
        }
        changeTags(doc.id) { repository.addTag(doc.id, tag) }
        return true
    }

    fun removeTag(tag: String) {
        val doc = mutableState.value.detail?.doc ?: return
        changeTags(doc.id) { repository.removeTag(doc.id, tag) }
    }

    fun addComment(body: String) {
        val docId = mutableState.value.openDocId ?: return
        launchCatching {
            repository.addComment(docId, body.trim())
            reloadComments(docId)
        }
    }

    fun deleteComment(commentId: String) {
        val docId = mutableState.value.openDocId ?: return
        launchCatching {
            repository.deleteComment(commentId)
            reloadComments(docId)
        }
    }

    private fun changeTags(docId: String, change: suspend () -> Unit) = launchCatching {
        change()
        val appTags = repository.appTags(docId)
        mutableState.update { state ->
            state.copy(
                docs = state.docs.map { if (it.id == docId) it.copy(appTags = appTags) else it },
                detail = state.detail?.takeIf { it.doc.id == docId }?.let { it.copy(doc = it.doc.copy(appTags = appTags)) },
            )
        }
    }

    private suspend fun reloadComments(docId: String) {
        val comments = repository.comments(docId)
        mutableState.update { state ->
            state.copy(detail = state.detail?.takeIf { it.doc.id == docId }?.copy(comments = comments))
        }
    }

    private suspend fun loadDetail(docId: String) {
        val doc = mutableState.value.docs.firstOrNull { it.id == docId }
        if (doc == null) {
            close()
            return
        }
        val detail = coroutineScope {
            val body = async { repository.body(docId) }
            val assets = async { repository.assets(docId) }
            val comments = async { repository.comments(docId) }
            val assetMap = assets.await().associateBy { it.name }
            DocDetail(doc, DocMarkdown.prepare(body.await(), assetMap.keys), assetMap, comments.await())
        }
        mutableState.update { if (it.openDocId == docId) it.copy(detail = detail) else it }
    }

    private companion object {
        const val SEARCH_DELAY_MS = 300L
    }
}

fun TagProblem.key(): StringKey = when (this) {
    TagProblem.INVALID -> StringKey.ERROR_INVALID_TAG
    TagProblem.DUPLICATE -> StringKey.ERROR_DUPLICATE_TAG
    TagProblem.TOO_MANY -> StringKey.ERROR_TOO_MANY_TAGS
}
