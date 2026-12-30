// Only replace rendered lines. The altar and quests match the original item components.
const bukvarQuestNames = {
  "allthetweaks:patrick_star": {
    "Infused Patrick Star": "bukvar.quests.item.infused_patrick_star"
  },
  "minecraft:painting": {
    "Nuke the Whales": "bukvar.quests.item.nuke_the_whales"
  },
  "minecraft:iron_sword": {
    "Sword of AlfredGG": "bukvar.quests.item.sword_of_alfredgg"
  },
  "minecraft:parrot_spawn_egg": {
    "Sketch Macaw": "bukvar.quests.item.sketch_macaw"
  },
  "dyenamics:amber_glazed_terracotta": {
    "ATM Star Block": "bukvar.quests.item.atm_star_block"
  },
  "chipped:smooth_yellow_concrete": {
    "Allthemodium Block": "bukvar.quests.item.allthemodium_block"
  },
  "chipped:cyan_concrete_bricks": {
    "Vibranium Block": "bukvar.quests.item.vibranium_block"
  },
  "chipped:purple_concrete_panel": {
    "Unobtainium Block": "bukvar.quests.item.unobtainium_block"
  },
  "ironfurnaces:million_furnace": {
    "Rainbow Furnace": "bukvar.quests.item.rainbow_furnace"
  },
  "minecraft:jack_o_lantern": {
    "Spooky Pumpkin": "bukvar.quests.item.spooky_pumpkin"
  },
  "minecraft:spruce_sapling": {
    "Christmas Tree Sapling": "bukvar.quests.item.christmas_tree_sapling"
  },
  "ftbfiltersystem:smart_filter": {
    "Crushers": "bukvar.quests.item.crushers",
    "Enrichers": "bukvar.quests.item.enrichers",
    "Smelters": "bukvar.quests.item.smelters",
    "Purifiers": "bukvar.quests.item.purifiers",
    "Purificaters": "bukvar.quests.item.purificaters",
    "Item Input": "bukvar.quests.item.item_input",
    "Item Output": "bukvar.quests.item.item_output",
    "Energy Input": "bukvar.quests.item.energy_input",
    "Fluid Input": "bukvar.quests.item.fluid_input",
    "Fluid Output": "bukvar.quests.item.fluid_output",
    "Uranium Rods": "bukvar.quests.item.uranium_rods",
    "HE Uranium Rods": "bukvar.quests.item.he_uranium_rods",
    "LE Uranium Rods": "bukvar.quests.item.le_uranium_rods",
    "LE Mox Rods": "bukvar.quests.item.le_mox_rods",
    "HE Mox Rods": "bukvar.quests.item.he_mox_rods"
  },
  "minecraft:bucket": {
    "Wooden Bucket": "bukvar.quests.item.wooden_bucket"
  },
  "minecraft:item_frame": {
    "Invisible Item Frame": "bukvar.quests.item.invisible_item_frame"
  },
  "minecraft:glow_item_frame": {
    "Invisible Glow Item Frame": "bukvar.quests.item.invisible_glow_item_frame"
  },
  "allthemodium:unobtainium_vibranium_alloy_block": {
    "Awakened Unobtainium-Vibranium Alloy Block": "bukvar.quests.item.awakened_unobtainium_vibranium_alloy_block"
  }
}

ItemEvents.modifyTooltips(event => {
  Object.keys(bukvarQuestNames).forEach(id => {
    event.modify(id, tooltip => tooltip.dynamic('bukvar_quest_names'))
  })
})

ItemEvents.dynamicTooltips('bukvar_quest_names', event => {
  const id = String(event.item.id)
  const names = bukvarQuestNames[id]
  if (!names || event.lines.size() === 0) return

  const first = event.lines.get(0)
  const original = String(first.getString())
  if (!Object.prototype.hasOwnProperty.call(names, original)) return
  if (String(event.item.getHoverName().getString()) !== original) return

  let title = Text.translatableWithFallback(names[original], original)
  const translated = String(title.getString())
  if (translated !== original) {
    // The two Rainbow Furnace tasks use different per-letter colours.
    if (id === 'ironfurnaces:million_furnace') {
      const letters = event.item.getHoverName().getSiblings()
      if (letters.size() === original.length) {
        title = Text.literal('')
        for (let i = 0; i < translated.length; i++) {
          const index = Math.floor(i * original.length / translated.length)
          title.append(Text.literal(translated.charAt(i)).setStyle(letters.get(index).getStyle()))
        }
      }
    }
    event.lines.set(0, title.setStyle(first.getStyle()))
  }

  if (id !== 'minecraft:iron_sword') return
  const lore = 'For those brave enough to slaughter the Mighty and Annoying Trader'
  for (let i = 1; i < event.lines.size(); i++) {
    const line = event.lines.get(i)
    if (String(line.getString()) !== lore) continue
    const text = Text.translatableWithFallback('bukvar.quests.lore.sword_of_alfredgg', lore)
    if (String(text.getString()) !== lore) event.lines.set(i, text.setStyle(line.getStyle()))
  }
})
