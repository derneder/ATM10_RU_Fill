package ru.derneder.bukvar;

import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;

class TranslationsTest {
    @Test
    void questsRespectLocaleTypesAndServerFallback() {
        var quests = Translations.quests();
        assertEquals(5598, quests.strings().size());
        assertEquals(3631, quests.lists().size());
        assertEquals(37, quests.captions().size());
        var original = Optional.of("Food and Farming");
        var key = "chapter.05E614FDA677D85E.title";
        assertEquals(Optional.of("Еда и фермерство"), quests.string("ru_ru", key, original));
        assertSame(original, quests.string("en_us", key, original));
        assertSame(original, quests.string("ru_ru", "quest.000.title", original));
        assertEquals(Optional.of("Электровоз"), quests.string("ru_ru", "image.123.title", Optional.of("Electric Locomotive")));
        assertEquals(Optional.of("Electric Locomotive"), quests.string("ru_ru", "quest.123.title", Optional.of("Electric Locomotive")));
        assertEquals("И другие спавнеры", quests.list("ru_ru", "chapter.0E81CBCD6B1D1895.chapter_subtitle", Optional.empty()).orElseThrow().getFirst());
        assertTrue(quests.list("en_us", "chapter.0E81CBCD6B1D1895.chapter_subtitle", Optional.empty()).isEmpty());
    }

    @Test
    void scriptEditsOnlyApplyOnceToUnmodifiedInput() {
        String[] source = {"first", "second"};
        var patch = new Translations.Script(Translations.digest("first\nsecond".getBytes(StandardCharsets.UTF_8)), Map.of(1, "new"));
        String[] result = patch.apply(source);
        assertArrayEquals(new String[]{"first", "new"}, result);
        assertArrayEquals(new String[]{"first", "second"}, source);
        assertSame(result, patch.apply(result));
        String[] custom = {"first", "custom"};
        assertSame(custom, patch.apply(custom));
    }

    @Test
    void dataKeepsStylesAndNonTextFieldsAndLeavesCustomFilesAlone() {
        byte[] source = """
            {"list":[{"text":"Key","bold":true}, "A"],"count":42}
            """.getBytes(StandardCharsets.UTF_8);
        var patch = Translations.GSON.fromJson("""
            {"sha256":"%s","changes":[{"path":["list",0],"key":"item.key"},{"path":["list",1],"key":"item.a"}]}
            """.formatted(Translations.digest(source)), Translations.Data.class);
        var expected = JsonParser.parseString("""
            {"list":[{"translate":"item.key","fallback":"Key","bold":true},{"translate":"item.a","fallback":"A"}],"count":42}
            """);
        assertEquals(expected, patch.apply(source).orElseThrow());
        assertTrue(patch.apply("{}".getBytes(StandardCharsets.UTF_8)).isEmpty());
    }
}
