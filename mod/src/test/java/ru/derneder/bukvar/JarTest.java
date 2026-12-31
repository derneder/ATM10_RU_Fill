package ru.derneder.bukvar;

import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.jar.JarFile;
import java.util.zip.ZipEntry;

import static java.nio.charset.StandardCharsets.UTF_8;
import static org.junit.jupiter.api.Assertions.*;

class JarTest {
    @Test
    void includesEveryPackResourceAndOnlyBukvarCode() throws IOException {
        var path = Path.of(System.getProperty("bukvar.jar"));
        String version = System.getProperty("bukvar.version");
        assertEquals("Bukvar-v" + version + ".jar", path.getFileName().toString());
        try (var jar = new JarFile(path.toFile())) {
            var names = new HashSet<String>();
            for (var entry : jar.stream().filter(e -> !e.isDirectory()).toList()) {
                String name = entry.getName();
                assertTrue(names.add(name), name);
                assertFalse(name.startsWith("kubejs/") || name.startsWith("config/") || name.endsWith(".zip")
                        || name.endsWith(".jar") || name.startsWith("fixtures/"), name);
                if (name.endsWith(".class")) assertTrue(name.startsWith("ru/derneder/bukvar/"), name);
                if (name.startsWith("translation/")) {
                    var original = Path.of("../pack", name.substring("translation/".length()));
                    assertArrayEquals(Files.readAllBytes(original), jar.getInputStream(entry).readAllBytes(), name);
                }
            }
            assertEquals(2493L, names.stream().filter(n -> n.startsWith("translation/")).count());
            String meta = read(jar, "META-INF/neoforge.mods.toml");
            assertTrue(meta.contains("version=\"" + version + "\""));
            assertTrue(meta.contains("displayName=\"Букварь\""));
            assertTrue(meta.contains("config=\"bukvar.mixins.json\""));
            var config = JsonParser.parseString(read(jar, "bukvar.mixins.json")).getAsJsonObject();
            String pkg = config.get("package").getAsString().replace('.', '/');
            for (String section : new String[] {"mixins", "client"}) {
                for (var item : config.getAsJsonArray(section)) {
                    assertTrue(names.contains(pkg + "/" + item.getAsString() + ".class"));
                }
            }
            for (String file : new String[] {"data.json", "scripts.json", "quests.json", "bukvar_loot.js", "bukvar_quest_tooltips.js"}) {
                assertTrue(names.contains("bukvar/" + file), file);
            }
        }
    }

    private static String read(JarFile jar, String name) throws IOException {
        ZipEntry entry = jar.getEntry(name);
        assertNotNull(entry, name);
        try (var input = jar.getInputStream(entry)) {
            return new String(input.readAllBytes(), UTF_8);
        }
    }
}
