package app.cozitopia.domain

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlinx.datetime.LocalDate

class DocLibraryTest {
    private fun doc(id: String, locations: List<String> = emptyList(), gitTags: List<String> = emptyList(), appTags: List<String> = emptyList()) =
        Doc(id, id, "", "de", locations.mapNotNull(Location::parse), gitTags, appTags, "a", LocalDate(2026, 1, 1))

    private val docs = listOf(
        doc("roof", listOf("outdoor/roof"), gitTags = listOf("winter")),
        doc("heating", listOf("indoor/basement", "indoor/kitchen"), gitTags = listOf("winter", "energy")),
        doc("bins", appTags = listOf("waste")),
        doc("fridge", listOf("indoor/kitchen"), gitTags = listOf("energy"), appTags = listOf("winter")),
    )

    @Test
    fun parsesLocations() {
        val parsed = listOf("indoor/living-room", "Outdoor/garden", "attic", "indoor/", "cellar/wine").map(Location::parse)

        assertEquals(
            listOf(Location(LocationKind.INDOOR, "living-room"), Location(LocationKind.OUTDOOR, "garden"), null, null, null),
            parsed,
        )
    }

    @Test
    fun groupsByLocationIndoorThenOutdoorThenEverywhere() {
        val sections = DocLibrary.sections(docs, DocGrouping.LOCATION)

        val summary = sections.map { it.group to it.docs.map(Doc::id) }

        assertEquals(
            listOf(
                DocGroup.At(Location(LocationKind.INDOOR, "basement")) to listOf("heating"),
                DocGroup.At(Location(LocationKind.INDOOR, "kitchen")) to listOf("fridge", "heating"),
                DocGroup.At(Location(LocationKind.OUTDOOR, "roof")) to listOf("roof"),
                DocGroup.Everywhere to listOf("bins"),
            ),
            summary,
        )
    }

    @Test
    fun groupsByGitAndAppTags() {
        val sections = DocLibrary.sections(docs + doc("untagged"), DocGrouping.TAG)

        val summary = sections.map { it.group to it.docs.map(Doc::id) }

        assertEquals(
            listOf(
                DocGroup.Tagged("energy") to listOf("fridge", "heating"),
                DocGroup.Tagged("waste") to listOf("bins"),
                DocGroup.Tagged("winter") to listOf("fridge", "heating", "roof"),
                DocGroup.Untagged to listOf("untagged"),
            ),
            summary,
        )
    }

    @Test
    fun filtersByAllSelectedTagsAndSearchHits() {
        val byTags = DocLibrary.filter(docs, setOf("winter", "energy"), null).map(Doc::id)
        val bySearch = DocLibrary.filter(docs, setOf("winter"), setOf("roof", "bins")).map(Doc::id)

        assertEquals(listOf("heating", "fridge"), byTags)
        assertEquals(listOf("roof"), bySearch)
    }

    @Test
    fun normalizesTags() {
        val normalized = listOf("  Winter Care ", "Roof\tGutter", "ok-1").map(DocTags::normalize)

        assertEquals(listOf("winter-care", "roof-gutter", "ok-1"), normalized)
    }

    @Test
    fun validatesTags() {
        val full = (1..10).map { "tag-$it" }

        val problems = listOf(
            DocTags.problem("winter_care", emptyList()),
            DocTags.problem("a".repeat(33), emptyList()),
            DocTags.problem("", emptyList()),
            DocTags.problem("roof", listOf("roof")),
            DocTags.problem("new", full),
        )

        assertEquals(
            listOf(TagProblem.INVALID, TagProblem.INVALID, TagProblem.INVALID, TagProblem.DUPLICATE, TagProblem.TOO_MANY),
            problems,
        )
        assertNull(DocTags.problem("a".repeat(32), full.take(9)))
    }

    @Test
    fun buildsPrefixSearchQuery() {
        val queries = listOf("Roof gutter", "  rain-water!  ", " -- ").map(DocSearch::tsQuery)

        assertEquals(listOf("roof:* & gutter:*", "rain:* & water:*", null), queries)
    }
}
