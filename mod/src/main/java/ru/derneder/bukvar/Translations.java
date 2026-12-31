package ru.derneder.bukvar;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.reflect.TypeToken;

import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;

import static java.nio.charset.StandardCharsets.UTF_8;

public final class Translations {
    static final Gson GSON = new Gson();

    private Translations() {}

    private static <T> T read(String file, TypeToken<T> type) {
        var stream = Objects.requireNonNull(Translations.class.getResourceAsStream("/bukvar/" + file), file);
        try (var reader = new InputStreamReader(stream, UTF_8)) {
            return GSON.fromJson(reader, type);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    static String digest(byte[] raw) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));
        } catch (NoSuchAlgorithmException e) {
            throw new AssertionError(e);
        }
    }

    // Only the client needs the quest dictionary. Keep it out of startup script loading.
    private static class QuestHolder {
        static final Quests TEXT = read("quests.json", TypeToken.get(Quests.class));
    }

    public static Quests quests() {
        return QuestHolder.TEXT;
    }

    public record Quests(Map<String, String> strings, Map<String, List<String>> lists, Map<String, String> captions) {
        public Optional<String> string(String locale, String key, Optional<String> original) {
            if (!"ru_ru".equals(locale)) return original;
            String value = strings.get(key);
            if (value == null && key.startsWith("image.") && original.isPresent()) {
                value = captions.get(original.get());
            }
            return value == null ? original : Optional.of(value);
        }

        public Optional<List<String>> list(String locale, String key, Optional<List<String>> original) {
            if (!"ru_ru".equals(locale)) return original;
            var value = lists.get(key);
            return value == null ? original : Optional.of(List.copyOf(value));
        }
    }

    static final Map<String, Script> SCRIPTS = read("scripts.json", new TypeToken<>() {});
    static final Map<String, Data> DATA = read("data.json", new TypeToken<>() {});

    record Script(String sha256, Map<Integer, String> lines) {
        String[] apply(String[] source) {
            if (!sha256.equals(digest(String.join("\n", source).getBytes(UTF_8)))) return source;
            String[] result = source.clone();
            lines.forEach((index, line) -> result[index] = line);
            return result;
        }
    }

    record Data(String sha256, List<Change> changes) {
        Optional<JsonElement> apply(byte[] source) {
            if (!sha256.equals(digest(source))) return Optional.empty();
            var root = JsonParser.parseString(new String(source, UTF_8));
            for (Change change : changes) change.apply(root);
            return Optional.of(root);
        }
    }

    // Paths contain both object field names and array indices. Preserve the existing
    // style, parameters and English fallback of every translated component.
    record Change(List<JsonElement> path, String key) {
        private JsonElement child(JsonElement parent, JsonElement field) {
            return parent.isJsonArray() ? parent.getAsJsonArray().get(field.getAsInt())
                    : parent.getAsJsonObject().get(field.getAsString());
        }

        void apply(JsonElement root) {
            JsonElement parent = root;
            for (int i = 0; i < path.size() - 1; i++) parent = child(parent, path.get(i));
            var field = path.getLast();
            var original = child(parent, field);
            JsonObject component = original.isJsonObject() ? original.getAsJsonObject() : new JsonObject();
            component.add("fallback", original.isJsonObject() ? component.remove("text") : original);
            component.addProperty("translate", key);
            if (parent.isJsonArray()) parent.getAsJsonArray().set(field.getAsInt(), component);
            else parent.getAsJsonObject().add(field.getAsString(), component);
        }
    }
}
