---
navigation:
  parent: ae2wtlib/ae2wtlib-index.md
  title: "Беспроводной терминал изготовления"
  icon: ae2:wireless_crafting_terminal
  position: 100
categories:
- ae2wtlib
item_ids:
  - ae2:wireless_crafting_terminal
---

# Беспроводной терминал изготовления

<ItemImage id="ae2:wireless_crafting_terminal" scale="3" />

<ItemLink id="ae2:wireless_crafting_terminal" /> — [беспроводная](wireless_terminals.md) версия терминала <ItemLink id="ae2:crafting_terminal" />.
AE2WTLib добавляет [автопополнение](restock.md) предметов из МЭ-сети и позволяет брать из неё предметы действием «Выбор блока».
С картой <ItemLink id="ae2wtlib:magnet_card" /> терминал также работает как магнит.

Этот терминал можно объединить с другими [беспроводными терминалами](wireless_terminals.md) в один <ItemLink id="ae2wtlib:wireless_universal_terminal" />.

AE2WTLib расширяет возможности действия «Выбор блока» (`Pick Block`) в Minecraft.
Если нужного предмета нет в инвентаре, терминал возьмёт его из сети.
Если выбранная ячейка занята, терминал также попытается убрать находящиеся в ней предметы в сеть.

## Интерфейс

См. [Терминалы](ae2:items-blocks-machines/terminals.md).

## Улучшения

<ItemLink id="ae2:wireless_crafting_terminal" /> поддерживает следующие [карты улучшений](ae2:items-blocks-machines/upgrade_cards.md):

*   <ItemLink id="ae2:energy_card" /> увеличивает ёмкость аккумулятора.
*   <ItemLink id="ae2wtlib:quantum_bridge_card" /> позволяет пользоваться терминалом на любом расстоянии, даже из других измерений, и автоматически заряжает его от МЭ-сети.
*   <ItemLink id="ae2wtlib:magnet_card" /> добавляет функцию магнита.

## Рецепт

<RecipeFor id="ae2:wireless_crafting_terminal" />
