package ru.derneder.bukvar.mixin;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import dev.latvian.mods.kubejs.client.ClientAssetPacks;
import net.minecraft.server.packs.PackResources;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import ru.derneder.bukvar.PackOrder;

import java.util.List;

@Mixin(value = ClientAssetPacks.class, remap = false)
abstract class ClientAssetPacksMixin {
    @ModifyReturnValue(method = "inject", at = @At("RETURN"))
    private List<PackResources> bukvar$prioritize(List<PackResources> packs) {
        return PackOrder.prioritize(packs, PackResources::packId);
    }
}
