package ru.derneder.bukvar.mixin;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import dev.ftb.mods.ftbquests.quest.QuestObjectBase;
import dev.ftb.mods.ftbquests.quest.translation.TranslationKey;
import dev.ftb.mods.ftbquests.quest.translation.TranslationManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import ru.derneder.bukvar.Translations;

import java.util.List;
import java.util.Optional;

// Resolve text at display time. FTB may replace the client's tables on every server sync.
@Mixin(value = TranslationManager.class, remap = false)
abstract class TranslationManagerMixin {
    @Shadow
    private static String makeKey(QuestObjectBase object, TranslationKey subKey) {
        throw new AssertionError();
    }

    @ModifyReturnValue(method = "getStringTranslation", at = @At("RETURN"))
    private Optional<String> bukvar$title(Optional<String> original, QuestObjectBase object, String locale, TranslationKey key) {
        if (!"ru_ru".equals(locale) || object.getQuestFile().isServerSide()) return original;
        return Translations.quests().string(locale, makeKey(object, key), original);
    }

    @ModifyReturnValue(method = "getStringListTranslation", at = @At("RETURN"))
    private Optional<List<String>> bukvar$description(Optional<List<String>> original, QuestObjectBase object, String locale, TranslationKey key) {
        if (!"ru_ru".equals(locale) || object.getQuestFile().isServerSide()) return original;
        return Translations.quests().list(locale, makeKey(object, key), original);
    }
}
