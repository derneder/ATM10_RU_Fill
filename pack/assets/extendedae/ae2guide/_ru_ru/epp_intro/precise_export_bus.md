---
navigation:
    parent: epp_intro/epp_intro-index.md
    title: "МЭ точная шина экспорта"
    icon: extendedae:precise_export_bus
categories:
- extended devices
item_ids:
- extendedae:precise_export_bus
---

# МЭ точная шина экспорта

<GameScene zoom="8" background="transparent">
  <ImportStructure src="../structure/cable_precise_export_bus.snbt"></ImportStructure>
</GameScene>

МЭ точная шина экспорта передаёт предметы или жидкости в заданном количестве. Шина срабатывает только тогда, когда ёмкость может принять всю партию.

## Пример

![Точная шина экспорта с партией из трёх булыжников](../pic/pre_bus_gui1.png)

При такой настройке шина экспортирует 3 булыжника за операцию. Если в сети осталось меньше 3 булыжников, экспорт прекращается.

![Сундук, в который партия целиком не помещается](../pic/pre_bus_gui2.png)

Экспорт также прекращается, если целевая ёмкость не вмещает всю партию. В этом примере в сундуке есть место только для 2 булыжников, поэтому шина останавливается.
