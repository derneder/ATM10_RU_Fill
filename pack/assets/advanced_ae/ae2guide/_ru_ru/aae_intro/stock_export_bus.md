---
navigation:
  parent: aae_intro/aae_intro-index.md
  title: "Шина экспорта запаса"
  icon: advanced_ae:stock_export_bus_part
categories:
  - advanced items
item_ids:
  - advanced_ae:stock_export_bus_part
---
# Шина экспорта запаса

<GameScene zoom="8" background="transparent">
  <ImportStructure src="../structure/cable_stock_export_bus.snbt"></ImportStructure>
</GameScene>

Шина экспорта запаса пополняет целевой инвентарь до заданного количества для каждой позиции фильтра. Она
учитывает текущее количество в инвентаре и добавляет только недостающее. Чтобы настроить шину, откройте
её интерфейс, перетащите нужный предмет в слот фильтра и нажмите среднюю кнопку мыши, чтобы задать
количество. Если в целевом инвентаре уже больше предметов или жидкости, чем задано в настройках, излишки
останутся на месте.
