package ru.derneder.bukvar.mixin;

import dev.latvian.mods.kubejs.server.ServerScriptManager;
import net.minecraft.server.packs.PackResources;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import ru.derneder.bukvar.KubeTranslations;

import java.util.List;

@Mixin(value = ServerScriptManager.class, remap = false)
abstract class ServerScriptManagerMixin {
    @Inject(method = "createPackResources", at = @At("RETURN"))
    private static void bukvar$translateData(List<PackResources> input, CallbackInfoReturnable<List<PackResources>> ci) {
        KubeTranslations.data(ci.getReturnValue());
    }
}
