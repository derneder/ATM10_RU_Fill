// The builder supplies bukvarLootNames, keyed by the original item ID and title.
// Keep the original stacks usable in vaults and translate items generated before the update.
ItemEvents.modifyTooltips(event => {
  Object.keys(bukvarLootNames).forEach(id => {
    event.modify(id, tooltip => tooltip.dynamic('bukvar_loot'))
  })
})

ItemEvents.dynamicTooltips('bukvar_loot', event => {
  const names = bukvarLootNames[String(event.item.id)]
  if (!names || event.lines.size() === 0) return
  const name = String(event.item.getHoverName().getString())
  if (!Object.prototype.hasOwnProperty.call(names, name)) return
  const labels = names[name]
  for (let i = 0; i < event.lines.size(); i++) {
    const line = event.lines.get(i)
    const source = String(line.getString())
    if ((i === 0) !== (source === name)) continue
    if (!Object.prototype.hasOwnProperty.call(labels, source)) continue
    const text = Text.translatableWithFallback(labels[source], source)
    if (String(text.getString()) !== source) {
      event.lines.set(i, text.setStyle(line.getStyle()))
    }
  }
})
