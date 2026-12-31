package ru.derneder.bukvar;

import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.List;
import java.util.zip.ZipFile;

import static org.junit.jupiter.api.Assertions.*;

class InstallationTest {
    private static final Path MC = Path.of(System.getProperty("atm10.reference"));

    @Test
    void packGoesAfterKubeJsWithoutChangingTheInputOrDuplicatingThePack() {
        var before = List.of("vanilla", "mod/bukvar:translation", "kubejs");
        var after = PackOrder.prioritize(before, id -> id);
        assertEquals(List.of("vanilla", "kubejs", "mod/bukvar:translation"), after);
        assertSame(after, PackOrder.prioritize(after, id -> id));
        assertEquals("mod/bukvar:translation", before.get(1));
        var empty = List.of("vanilla", "kubejs");
        assertSame(empty, PackOrder.prioritize(empty, id -> id));
    }

    private static String[] scriptLines(String text) {
        return text.lines().map(s -> {
            String trimmed = s.trim();
            return trimmed.isEmpty() || trimmed.startsWith("//") || trimmed.startsWith("import ") ? "" : s;
        }).toArray(String[]::new);
    }

    @Test
    void scriptsMatchTheVerifiedTranslations() throws IOException {
        assertEquals(8, Translations.SCRIPTS.size());
        for (var entry : Translations.SCRIPTS.entrySet()) {
            var name = "kubejs/" + entry.getKey();
            var raw = scriptLines(Files.readString(MC.resolve(name)));
            var translated = entry.getValue().apply(raw);
            assertNotSame(raw, translated, name);
            assertArrayEquals(scriptLines(Files.readString(fixture(name))), translated, name);
            assertSame(translated, entry.getValue().apply(translated), name);
        }
    }

    private static Path fixture(String name) {
        return Path.of(System.getProperty("atm10.fixtures")).resolve(name);
    }

    @Test
    void dataChangesOnlyTranslateTextInEveryMatchingOriginal() throws IOException {
        assertEquals(24, Translations.DATA.size());
        var spec = JsonParser.parseString(Files.readString(Path.of("../localization/atm10-8.8/content.json")))
                .getAsJsonObject().getAsJsonObject("data");
        for (var entry : Translations.DATA.entrySet()) {
            var name = "data/" + entry.getKey().replace(':', '/');
            byte[] raw;
            if (spec.has(name)) {
                var mod = spec.getAsJsonObject(name).get("jar").getAsString();
                try (var jar = new ZipFile(MC.resolve("mods").resolve(mod).toFile())) {
                    raw = jar.getInputStream(jar.getEntry(name)).readAllBytes();
                }
            } else {
                raw = Files.readAllBytes(MC.resolve("kubejs/" + name));
            }
            var expected = JsonParser.parseString(Files.readString(fixture("kubejs/" + name)));
            assertEquals(expected, entry.getValue().apply(raw).orElseThrow(), name);
            assertTrue(entry.getValue().apply(Arrays.copyOf(raw, raw.length + 1)).isEmpty(), name);
        }
    }
}
