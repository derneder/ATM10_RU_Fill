package ru.derneder.bukvar;

import com.mojang.logging.LogUtils;
import dev.latvian.mods.kubejs.script.ScriptFile;
import dev.latvian.mods.kubejs.script.ScriptFileInfo;
import dev.latvian.mods.kubejs.script.ScriptManager;
import dev.latvian.mods.kubejs.script.ScriptType;
import dev.latvian.mods.kubejs.script.data.GeneratedData;
import dev.latvian.mods.kubejs.script.data.GeneratedDataStage;
import dev.latvian.mods.kubejs.script.data.VirtualDataPack;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.PackResources;
import net.minecraft.server.packs.PackType;
import net.neoforged.fml.ModList;
import org.slf4j.Logger;

import java.io.IOException;
import java.nio.file.Files;
import java.util.List;

public final class KubeTranslations {
    private static final Logger LOG = LogUtils.getLogger();

    private KubeTranslations() {}

    public static void scripts(ScriptManager manager) {
        var directory = manager.scriptType.path;
        var name = directory.getFileName().toString();
        var pack = manager.packs.get(name);
        if (pack == null) return;

        for (var file : pack.scripts) {
            var patch = Translations.SCRIPTS.get(name + "/" + file.info.file);
            if (patch != null) {
                var translated = patch.apply(file.lines);
                if (translated == file.lines) LOG.debug("Skipping modified script {}", file.info.file);
                file.lines = translated;
            }
        }

        if (manager.scriptType != ScriptType.CLIENT) return;
        var mod = ModList.get().getModFileById("bukvar").getFile();
        for (String file : List.of("bukvar_loot.js", "bukvar_quest_tooltips.js")) {
            // Players upgrading from the ZIP may already have these event handlers.
            if (Files.exists(directory.resolve(file))) continue;
            try {
                var info = new ScriptFileInfo(pack.info, mod.findResource("bukvar", file), file);
                pack.scripts.add(new ScriptFile(pack, info));
            } catch (Exception e) {
                LOG.warn("Cannot load Bukvar tooltips from {}", file, e);
            }
        }
    }

    public static void data(List<PackResources> packs) {
        // KubeJS creates its LAST virtual pack after all ordinary data sources.
        if (packs.isEmpty() || !(packs.getLast() instanceof VirtualDataPack target)
                || target.stage != GeneratedDataStage.LAST) return;

        Translations.DATA.forEach((name, patch) -> {
            var id = ResourceLocation.parse(name);
            for (var pack : packs.reversed()) {
                try {
                    var resource = pack.getResource(PackType.SERVER_DATA, id);
                    if (resource == null) continue;
                    try (var input = resource.get()) {
                        patch.apply(input.readNBytes(1024 * 1024)).ifPresent(translated ->
                                target.add(GeneratedData.json(id, () -> translated)));
                    }
                } catch (IOException | RuntimeException e) {
                    LOG.warn("Cannot translate {}", id, e);
                }
                // A custom override must always win over the original below it.
                break;
            }
        });
    }
}
