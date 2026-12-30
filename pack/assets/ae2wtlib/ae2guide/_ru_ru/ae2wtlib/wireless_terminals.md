---
navigation:
  parent: ae2wtlib/ae2wtlib-index.md
  title: "Беспроводные терминалы AE2WTLib"
  icon: ae2wtlib:wireless_universal_terminal
  position: 10
categories:
- ae2wtlib
item_ids:
  - ae2wtlib:wireless_pattern_encoding_terminal
  - ae2wtlib:wireless_pattern_access_terminal
---

# Беспроводные терминалы

<ItemGrid>
  <ItemIcon id="ae2wtlib:wireless_universal_terminal" />
  <ItemIcon id="ae2:wireless_crafting_terminal" />
  <ItemIcon id="ae2wtlib:wireless_pattern_encoding_terminal" />
  <ItemIcon id="ae2wtlib:wireless_pattern_access_terminal" />
</ItemGrid>

Все беспроводные терминалы AE2WTLib поддерживают энергетическую карту (<ItemLink id="ae2:energy_card" />) и карту квантового моста (<ItemLink id="ae2wtlib:quantum_bridge_card" />).
Их можно объединить в один <ItemLink id="ae2wtlib:wireless_universal_terminal" />.

Как и обычный <ItemLink id="ae2:wireless_terminal" /> из AE2, эти терминалы можно открывать назначенной клавишей.
Если установлен мод с поддержкой API Curios, терминал можно поместить в ячейку аксессуаров.

К сети все эти терминалы привязываются так же, как обычный <ItemLink id="ae2:wireless_terminal" />, с помощью устройства <ItemLink id="ae2:wireless_access_point" />.

## Беспроводной универсальный терминал

<ItemImage id="ae2wtlib:wireless_universal_terminal" scale="3" />

<ItemLink id="ae2wtlib:wireless_universal_terminal" /> объединяет несколько беспроводных терминалов в одном предмете.

## Беспроводной терминал изготовления

<ItemImage id="ae2:wireless_crafting_terminal" scale="3" />

<ItemLink id="ae2:wireless_crafting_terminal" /> — беспроводная версия терминала изготовления.
По сравнению с базовым AE2 у него есть [дополнительные возможности](wireless_crafting_terminal.md).

## Беспроводной терминал кодирования шаблонов

<ItemImage id="ae2wtlib:wireless_pattern_encoding_terminal" scale="3" />

Беспроводная версия терминала <ItemLink id="ae2:pattern_encoding_terminal" />.

<RecipeFor id="ae2wtlib:wireless_pattern_encoding_terminal" />

## Беспроводной терминал доступа к шаблонам

<ItemImage id="ae2wtlib:wireless_pattern_access_terminal" scale="3" />

Беспроводная версия терминала <ItemLink id="ae2:pattern_access_terminal" />.

<RecipeFor id="ae2wtlib:wireless_pattern_access_terminal" />

## Терминалы из других дополнений

Большинство беспроводных терминалов из других дополнений также совместимы с устройством <ItemLink id="ae2wtlib:wireless_universal_terminal" />.

## Несовместимые терминалы

Обычный <ItemLink id="ae2:wireless_terminal" /> нельзя установить в <ItemLink id="ae2wtlib:wireless_universal_terminal" />:
его функции уже есть у устройства <ItemLink id="ae2:wireless_crafting_terminal" />.
Обычный беспроводной терминал также не поддерживает карту квантового моста (<ItemLink id="ae2wtlib:quantum_bridge_card" />).
