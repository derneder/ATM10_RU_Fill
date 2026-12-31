package ru.derneder.bukvar;

import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.Pack;
import net.minecraft.server.packs.repository.PackSource;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.AddPackFindersEvent;

@Mod("bukvar")
public final class Bukvar {
    public Bukvar(IEventBus bus) {
        bus.addListener(AddPackFindersEvent.class, event -> event.addPackFinders(
                ResourceLocation.fromNamespaceAndPath("bukvar", "translation"),
                PackType.CLIENT_RESOURCES, Component.literal("Букварь"), PackSource.BUILT_IN,
                true, Pack.Position.TOP));
    }
}
