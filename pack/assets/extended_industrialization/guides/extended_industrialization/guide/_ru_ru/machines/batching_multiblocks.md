---
navigation:
  title: "Мультиблоки с пакетной обработкой"
  icon: "processing_array"
  parent: extended_industrialization:machines.md
categories:
  - machines
item_ids:
  - extended_industrialization:large_steam_furnace
  - extended_industrialization:large_steam_macerator
  - extended_industrialization:large_electric_furnace
  - extended_industrialization:large_electric_macerator
  - extended_industrialization:processing_array
---

# Мультиблоки с пакетной обработкой

Некоторые мультиблоки работают по тем же рецептам, что и обычные механизмы того же типа, но обрабатывают сразу
несколько порций сырья. Если предельный размер партии равен Y, за цикл мультиблок расходует от 1× до Y× обычного количества сырья
и выдаёт соответствующее количество продукции. Расход EU/t также умножается на число порций, которые обрабатываются
одновременно.

Максимальный размер партии зависит от мультиблока. Точное значение указано в подсказке к предмету механизма.

Как и обычные механизмы, такие мультиблоки выполняют только один вид рецепта за раз.

## Большие печи

Размер партии большой электрической печи зависит от установленных нагревательных катушек, как и в электрической
доменной печи. В подсказке к каждой катушке указано, какой размер партии она обеспечивает в большой электрической печи.

<Row>
	<RecipeFor id="extended_industrialization:large_steam_furnace" />
	<RecipeFor id="extended_industrialization:large_electric_furnace" />
</Row>

<GameScene zoom="2" interactive={true} fullWidth={true}>
    <MultiblockShape controller="extended_industrialization:large_steam_furnace" />
    <MultiblockShape controller="extended_industrialization:large_electric_furnace" x="-6" y="-1" z="-6" />
</GameScene>

## Большие измельчители

<Row>
	<RecipeFor id="extended_industrialization:large_steam_macerator" />
	<RecipeFor id="extended_industrialization:large_electric_macerator" />
</Row>

<GameScene zoom="2" interactive={true} fullWidth={true}>
    <MultiblockShape controller="extended_industrialization:large_steam_macerator" />
    <MultiblockShape controller="extended_industrialization:large_electric_macerator" x="-6" z="-6" />
</GameScene>

## Обрабатывающий массив

Обрабатывающий массив выполняет партиями рецепты одноблочных электрических механизмов. Поместите нужный механизм
в интерфейс массива. Максимальный размер партии зависит от размера массива и количества установленных в него механизмов.

<RecipeFor id="extended_industrialization:processing_array" />

<GameScene zoom="2" interactive={true} fullWidth={true}>
    <MultiblockShape controller="extended_industrialization:processing_array" />
    <MultiblockShape controller="extended_industrialization:processing_array" useBigShape={true} x="-6" z="-8" />
</GameScene>
