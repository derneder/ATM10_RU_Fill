---
navigation:
  title: "Массив параллельной обработки"
  icon: "multi_processing_array"
  parent: "machines/machines-index.md"
  position: 3
item_ids:
  - multi_processing_array
---

# Массив параллельной обработки

## Сборка и размер партии

<GameScene zoom="1" interactive={true} fullWidth={true}>
    <MultiblockShape controller="multi_processing_array" />
    <MultiblockShape controller="multi_processing_array" x="-6" useBigShape={true} />
</GameScene>

<Recipe id="machines/multi_processing_array/craft" />

Массив параллельной обработки — мультиблок, который может выполнять партиями рецепты почти любых мультиблоков.
Размер партии зависит от размера массива.

Массив ускоряет производство, особенно если выполнение рецепта занимает много времени. Он также экономит место
на заводе, объединяя работу нескольких механизмов в одном.
