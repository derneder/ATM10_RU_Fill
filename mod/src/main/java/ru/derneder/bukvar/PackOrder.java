package ru.derneder.bukvar;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;

public final class PackOrder {
    private PackOrder() {}

    // KubeJS appends its own generated languages and manuals after NeoForge's TOP packs.
    public static <T> List<T> prioritize(List<T> packs, Function<T, String> id) {
        for (int i = 0; i < packs.size() - 1; i++) {
            if ("mod/bukvar:translation".equals(id.apply(packs.get(i)))) {
                var reordered = new ArrayList<>(packs);
                reordered.add(reordered.remove(i));
                return reordered;
            }
        }
        return packs;
    }
}
