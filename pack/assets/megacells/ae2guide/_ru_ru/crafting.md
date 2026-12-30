---
navigation:
  title: Автокрафт MEGA
  icon: 256m_crafting_storage
  parent: index.md
  position: 020
categories:
  - megacells
item_ids:
  - mega_crafting_unit
  - 1m_crafting_storage
  - 4m_crafting_storage
  - 16m_crafting_storage
  - 64m_crafting_storage
  - 256m_crafting_storage
  - mega_crafting_accelerator
  - mega_crafting_monitor
  - mega_pattern_provider
  - cable_mega_pattern_provider
---

# MEGA Cells — автокрафт

<GameScene zoom="6" background="transparent">
  <ImportStructure src="assets/assemblies/crafting_cpu.snbt" />
  <IsometricCamera yaw="195" pitch="10" />
</GameScene>

## [ЦП изготовления](ae2:items-blocks-machines/crafting_cpu_multiblock.md) MEGA

<Row>
  <BlockImage id="mega_crafting_unit" scale="4" />
  <BlockImage id="1m_crafting_storage" scale="4" />
  <BlockImage id="4m_crafting_storage" scale="4" />
  <BlockImage id="16m_crafting_storage" scale="4" />
  <BlockImage id="64m_crafting_storage" scale="4" />
  <BlockImage id="256m_crafting_storage" scale="4" />
</Row>

Как и у ячеек хранения, у хранилищ для ЦП изготовления в MEGA есть уровни повышенной ёмкости. Для работы с таким
объёмом памяти нужна особая версия <ItemLink id="ae2:crafting_unit" />. С дополнительной памятью ЦП легко справится
даже с самыми крупными заданиями, а в чёрном цвете он ещё и *здорово смотрится*.

<RecipeFor id="mega_crafting_unit" />
<RecipeFor id="1m_crafting_storage" />
<RecipeFor id="4m_crafting_storage" />
<RecipeFor id="16m_crafting_storage" />
<RecipeFor id="64m_crafting_storage" />
<RecipeFor id="256m_crafting_storage" />

У MEGA есть и собственная версия <ItemLink id="ae2:crafting_accelerator" />. Обычный сопроцессор добавляет один
поток обработки, а здесь каждый блок добавляет целых *четыре*.

<BlockImage id="mega_crafting_accelerator" scale="4" />
<RecipeFor id="mega_crafting_accelerator" />

Для полноты комплекта в MEGA предусмотрен и аналог <ItemLink id="ae2:crafting_monitor" />. Он работает так же,
как обычный монитор, и сочетается с остальными блоками MEGA, если вы хотите собрать весь ЦП в одном тёмном оформлении.

<BlockImage id="mega_crafting_monitor" scale="4" />
<RecipeFor id="mega_crafting_monitor" />

## МЕГА поставщик шаблонов

<Row>
  <BlockImage id="mega_pattern_provider" scale="4" />
  <GameScene zoom="4" background="transparent">
    <ImportStructure src="assets/assemblies/cable_mega_pattern_provider.snbt" />
  </GameScene>
</Row>

**МЕГА поставщик шаблонов** продолжает ряд устройств AE2 повышенной ёмкости. Он вмещает вдвое больше шаблонов,
чем <ItemLink id="ae2:pattern_provider" />, и может работать с 18 шаблонами. Он принимает только
[**шаблоны обработки**](ae2:items-blocks-machines/patterns.md), поэтому для работы с
<ItemLink id="ae2:molecular_assembler" /> он не подходит.

<Row>
  <RecipeFor id="mega_pattern_provider" />
  <RecipeFor id="cable_mega_pattern_provider" />
</Row>
