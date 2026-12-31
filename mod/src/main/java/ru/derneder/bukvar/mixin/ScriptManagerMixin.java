package ru.derneder.bukvar.mixin;

import dev.latvian.mods.kubejs.script.ScriptManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.derneder.bukvar.KubeTranslations;

@Mixin(value = ScriptManager.class, remap = false)
abstract class ScriptManagerMixin {
    @Inject(method = "loadFromDirectory", at = @At("RETURN"))
    private void bukvar$translateScripts(CallbackInfo ci) {
        KubeTranslations.scripts((ScriptManager) (Object) this);
    }
}
