---
navigation:
  title: "Пиролизная печь"
  icon: "pyrolyse_oven"
  parent: "machines/machines-index.md"
  position: 2
item_ids:
  - industrialization_overdrive:pyrolyse_oven
---

# Пиролизная печь

## Сборка и рецепты

<GameScene zoom="2" interactive={true} fullWidth={true}>
    <MultiblockShape controller="industrialization_overdrive:pyrolyse_oven" />
</GameScene>

<Recipe id="industrialization_overdrive:machines/pyrolyse_oven/craft" />

Пиролизная печь — улучшенная версия блока <ItemLink id="modern_industrialization:coke_oven"/>. Она работает
на электричестве вместо пара.

Она выполняет те же рецепты, что и коксовальная печь, и поддерживает разгон, который заметно ускоряет обработку.

Печь также может выполнять один и тот же рецепт несколько раз за цикл (пакетная обработка). Размер партии зависит
от установленных нагревательных катушек.

Кроме того, печь перерабатывает древесину в древесный уголь в соотношении 4:5 и даёт креозот как побочный продукт.
