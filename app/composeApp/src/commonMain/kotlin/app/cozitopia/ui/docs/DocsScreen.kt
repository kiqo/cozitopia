package app.cozitopia.ui.docs

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.toggleable
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.MenuBook
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.navigationevent.NavigationEventInfo
import androidx.navigationevent.compose.NavigationBackHandler
import androidx.navigationevent.compose.rememberNavigationEventState
import app.cozitopia.domain.CommentStatus
import app.cozitopia.domain.Doc
import app.cozitopia.domain.DocComment
import app.cozitopia.domain.DocDetail
import app.cozitopia.domain.DocGroup
import app.cozitopia.domain.DocGrouping
import app.cozitopia.domain.DocTags
import app.cozitopia.i18n.LocalStrings
import app.cozitopia.i18n.StringKey
import app.cozitopia.i18n.Strings
import app.cozitopia.i18n.key
import app.cozitopia.ui.CreamCard
import app.cozitopia.ui.EmptyState
import app.cozitopia.ui.FieldLabel
import app.cozitopia.ui.HintText
import app.cozitopia.ui.HomieTones
import app.cozitopia.ui.InitialAvatar
import app.cozitopia.ui.LabeledTextField
import app.cozitopia.ui.LocalWideLayout
import app.cozitopia.ui.NeutralTone
import app.cozitopia.ui.PageHeader
import app.cozitopia.ui.PrimaryButton
import app.cozitopia.ui.ScreenColumn
import app.cozitopia.ui.SecondaryButton
import app.cozitopia.ui.SectionCard
import app.cozitopia.ui.SectionTitle
import app.cozitopia.ui.SoftChip
import app.cozitopia.ui.TertiaryButton
import app.cozitopia.ui.cozyFieldColors
import kotlinx.datetime.TimeZone
import kotlinx.datetime.toLocalDateTime

private const val MAX_COMMENT_LENGTH = 2000
private val LangTone = HomieTones[3]
private val LocationTone = HomieTones[1]

@Composable
fun DocsScreen(viewModel: DocsViewModel, myUserId: String) {
    val state by viewModel.state.collectAsState()
    LaunchedEffect(viewModel) { viewModel.refresh() }
    NavigationBackHandler(
        state = rememberNavigationEventState(NavigationEventInfo.None),
        isBackEnabled = state.openDocId != null,
        onBackCompleted = viewModel::close,
    )
    if (state.openDocId == null) DocList(state, viewModel) else DocView(state, viewModel, myUserId)
}

@Composable
private fun DocList(state: DocsState, viewModel: DocsViewModel) {
    val strings = LocalStrings.current
    ScreenColumn {
        PageHeader(strings(StringKey.DOCS_TITLE), strings(StringKey.SUBTITLE_DOCS))
        when {
            !state.loaded -> HintText(strings(StringKey.LOADING))
            state.docs.isEmpty() -> EmptyState(
                icon = Icons.AutoMirrored.Outlined.MenuBook,
                title = strings(StringKey.DOCS_EMPTY_TITLE),
                body = strings(StringKey.DOCS_EMPTY_BODY),
            )
            else -> {
                SearchCard(state, viewModel)
                val sections = state.sections
                if (sections.isEmpty()) HintText(strings(StringKey.DOCS_NO_MATCH))
                sections.forEach { section ->
                    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        SectionTitle(section.group.label(strings), trailing = section.docs.size.toString())
                        SectionCard(Modifier.fillMaxWidth(), padding = 8.dp) {
                            section.docs.forEachIndexed { index, doc ->
                                if (index > 0) {
                                    HorizontalDivider(Modifier.padding(horizontal = 16.dp), color = MaterialTheme.colorScheme.outlineVariant)
                                }
                                DocRow(doc) { viewModel.open(doc.id) }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SearchCard(state: DocsState, viewModel: DocsViewModel) {
    val strings = LocalStrings.current
    SectionCard(Modifier.fillMaxWidth()) {
        LabeledTextField(
            label = strings(StringKey.DOCS_SEARCH),
            value = state.query,
            onValueChange = viewModel::search,
            placeholder = strings(StringKey.DOCS_SEARCH_PLACEHOLDER),
            trailing = { Icon(Icons.Outlined.Search, contentDescription = null) },
        )
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            DocGrouping.entries.forEach { grouping ->
                ToggleChip(strings(grouping.key()), state.grouping == grouping) { viewModel.groupBy(grouping) }
            }
        }
        val tags = state.allTags
        if (tags.isNotEmpty()) {
            Column {
                FieldLabel(strings(StringKey.FILTER_TAGS))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    tags.forEach { tag -> ToggleChip(tag, tag in state.selectedTags) { viewModel.toggleTag(tag) } }
                }
            }
        }
    }
}

@Composable
private fun ToggleChip(text: String, selected: Boolean, onToggle: () -> Unit) {
    val tone = if (selected) MaterialTheme.colorScheme.secondaryContainer else Color.Transparent
    Box(
        contentAlignment = Alignment.Center,
        modifier = Modifier
            .heightIn(min = 36.dp)
            .clip(MaterialTheme.shapes.small)
            .background(tone)
            .border(1.dp, MaterialTheme.colorScheme.outlineVariant, MaterialTheme.shapes.small)
            .toggleable(value = selected, role = Role.Checkbox, onValueChange = { onToggle() })
            .padding(horizontal = 12.dp),
    ) {
        Text(
            text,
            style = MaterialTheme.typography.labelMedium,
            color = if (selected) MaterialTheme.colorScheme.onSecondaryContainer else MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

@Composable
private fun DocRow(doc: Doc, onOpen: () -> Unit) {
    Column(
        verticalArrangement = Arrangement.spacedBy(6.dp),
        modifier = Modifier
            .fillMaxWidth()
            .clip(MaterialTheme.shapes.large)
            .clickable(role = Role.Button, onClick = onOpen)
            .padding(16.dp),
    ) {
        Text(doc.title, style = MaterialTheme.typography.titleMedium, maxLines = 2, overflow = TextOverflow.Ellipsis)
        if (doc.summary.isNotBlank()) {
            Text(
                doc.summary,
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                maxLines = 3,
                overflow = TextOverflow.Ellipsis,
            )
        }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            SoftChip(doc.lang.uppercase(), LangTone)
            doc.tags.forEach { SoftChip(it, NeutralTone) }
        }
    }
}

@Composable
private fun DocView(state: DocsState, viewModel: DocsViewModel, myUserId: String) {
    val strings = LocalStrings.current
    val wide = LocalWideLayout.current
    val detail = state.detail
    ScreenColumn {
        TertiaryButton(strings(StringKey.DOC_BACK), viewModel::close)
        if (detail == null) {
            HintText(strings(StringKey.LOADING))
            return@ScreenColumn
        }
        val doc = detail.doc
        PageHeader(doc.title, doc.summary)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            SoftChip(doc.lang.uppercase(), LangTone)
            doc.locations.forEach { SoftChip(DocGroup.At(it).label(strings), LocationTone) }
            if (doc.locations.isEmpty()) SoftChip(strings(StringKey.LOCATION_EVERYWHERE), LocationTone)
        }
        HintText(strings(StringKey.DOC_META, "author" to doc.author, "date" to strings.date(doc.updated)))
        val side: @Composable (Modifier) -> Unit = { modifier ->
            Column(modifier, verticalArrangement = Arrangement.spacedBy(16.dp)) {
                TagsCard(doc, viewModel)
                CommentsCard(detail, viewModel, myUserId)
            }
        }
        if (wide) {
            Row(horizontalArrangement = Arrangement.spacedBy(32.dp)) {
                Article(detail, Modifier.weight(1.8f))
                side(Modifier.weight(1f))
            }
        } else {
            Article(detail, Modifier.fillMaxWidth())
            side(Modifier.fillMaxWidth())
        }
    }
}

@Composable
private fun Article(detail: DocDetail, modifier: Modifier) {
    SectionCard(modifier) {
        DocMarkdownView(detail.content.markdown, detail.assets)
        if (detail.content.sources.isNotEmpty()) {
            HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            FieldLabel(LocalStrings.current(StringKey.DOC_SOURCES))
            DocSourcesView(detail.content.sources)
        }
    }
}

@Composable
private fun TagsCard(doc: Doc, viewModel: DocsViewModel) {
    val strings = LocalStrings.current
    var input by remember(doc.id) { mutableStateOf("") }
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        SectionTitle(strings(StringKey.TAGS), trailing = "${doc.tags.size}/${DocTags.MAX_TAGS}")
        SectionCard(Modifier.fillMaxWidth()) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                doc.gitTags.forEach { SoftChip(it, NeutralTone) }
                doc.appTags.filterNot { it in doc.gitTags }.forEach { tag ->
                    AppTagChip(tag, strings(StringKey.REMOVE_TAG, "tag" to tag)) { viewModel.removeTag(tag) }
                }
            }
            LabeledTextField(
                label = strings(StringKey.ADD_TAG),
                value = input,
                onValueChange = { input = it },
                placeholder = strings(StringKey.TAG_PLACEHOLDER),
            )
            SecondaryButton(
                text = strings(StringKey.ADD_TAG),
                onClick = { if (viewModel.addTag(input)) input = "" },
                enabled = input.isNotBlank() && doc.tags.size < DocTags.MAX_TAGS,
                modifier = Modifier.fillMaxWidth(),
            )
            HintText(strings(StringKey.TAG_HINT))
        }
    }
}

@Composable
private fun AppTagChip(tag: String, removeLabel: String, onRemove: () -> Unit) {
    val tone = HomieTones[2]
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.clip(MaterialTheme.shapes.small).background(tone.container).padding(start = 12.dp),
    ) {
        Text(tag, style = MaterialTheme.typography.labelMedium, color = tone.content)
        IconButton(onClick = onRemove, modifier = Modifier.size(32.dp)) {
            Icon(Icons.Filled.Close, contentDescription = removeLabel, tint = tone.content, modifier = Modifier.size(16.dp))
        }
    }
}

@Composable
private fun CommentsCard(detail: DocDetail, viewModel: DocsViewModel, myUserId: String) {
    val strings = LocalStrings.current
    var text by remember(detail.doc.id) { mutableStateOf("") }
    var deleting by remember { mutableStateOf<DocComment?>(null) }
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        SectionTitle(strings(StringKey.COMMENTS), trailing = detail.comments.size.toString())
        SectionCard(Modifier.fillMaxWidth()) {
            if (detail.comments.isEmpty()) HintText(strings(StringKey.NO_COMMENTS))
            detail.comments.forEach { comment ->
                CommentRow(comment, comment.authorId == myUserId) { deleting = comment }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            }
            OutlinedTextField(
                value = text,
                onValueChange = { if (it.length <= MAX_COMMENT_LENGTH) text = it },
                placeholder = { Text(strings(StringKey.COMMENT_PLACEHOLDER)) },
                minLines = 3,
                supportingText = { Text("${text.length}/$MAX_COMMENT_LENGTH") },
                shape = MaterialTheme.shapes.medium,
                colors = cozyFieldColors(),
                modifier = Modifier.fillMaxWidth(),
            )
            PrimaryButton(
                text = strings(StringKey.ADD_COMMENT),
                onClick = {
                    viewModel.addComment(text)
                    text = ""
                },
                enabled = text.isNotBlank(),
                modifier = Modifier.fillMaxWidth(),
            )
            HintText(strings(StringKey.COMMENT_HINT))
        }
    }
    deleting?.let { comment ->
        AlertDialog(
            onDismissRequest = { deleting = null },
            containerColor = CreamCard,
            shape = MaterialTheme.shapes.extraLarge,
            title = { Text(strings(StringKey.DELETE_COMMENT), style = MaterialTheme.typography.headlineSmall) },
            text = { Text(comment.body, maxLines = 4, overflow = TextOverflow.Ellipsis) },
            confirmButton = {
                PrimaryButton(strings(StringKey.DELETE), {
                    deleting = null
                    viewModel.deleteComment(comment.id)
                })
            },
            dismissButton = { TertiaryButton(strings(StringKey.CANCEL), { deleting = null }) },
        )
    }
}

@Composable
private fun CommentRow(comment: DocComment, own: Boolean, onDelete: () -> Unit) {
    val strings = LocalStrings.current
    val name = comment.authorName ?: strings(StringKey.FORMER_HOMIE)
    val date = comment.createdAt.toLocalDateTime(TimeZone.currentSystemDefault()).date
    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        InitialAvatar(name, HomieTones[comment.authorId.hashCode().mod(HomieTones.size)], size = 36.dp)
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    name,
                    style = MaterialTheme.typography.titleSmall,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f, fill = false),
                )
                HintText(strings.date(date))
            }
            Text(comment.body, style = MaterialTheme.typography.bodyMedium)
            SoftChip(strings(comment.status.key()), if (comment.status == CommentStatus.OPEN) HomieTones[0] else LocationTone)
        }
        if (own) {
            IconButton(onClick = onDelete) {
                Icon(
                    Icons.Outlined.DeleteOutline,
                    contentDescription = strings(StringKey.DELETE_COMMENT),
                    tint = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
}

private fun DocGroup.label(strings: Strings): String = when (this) {
    is DocGroup.At -> "${strings(location.kind.key())} / ${location.name.replace('-', ' ').replaceFirstChar { it.uppercase() }}"
    DocGroup.Everywhere -> strings(StringKey.LOCATION_EVERYWHERE)
    is DocGroup.Tagged -> tag
    DocGroup.Untagged -> strings(StringKey.NO_TAGS)
}
