---
navigation:
    parent: epp_intro/epp_intro-index.md
    title: "МЭ пороговая шина экспорта"
    icon: extendedae:threshold_export_bus
categories:
- extended devices
item_ids:
- extendedae:threshold_export_bus
---

# МЭ пороговая шина экспорта

<GameScene zoom="8" background="transparent">
  <ImportStructure src="../structure/cable_threshold_export_bus.snbt"></ImportStructure>
</GameScene>

МЭ пороговая шина экспорта срабатывает, когда количество заданного предмета в МЭ-сети выше или ниже порога, в зависимости от выбранного режима.

## Пример

![Пороговая шина экспорта в режиме работы выше порога](../pic/thr_bus_gui1.png)

Порог для меди установлен на 128. Шина экспортирует медь, когда её количество в сети превышает 128.

![Пороговая шина экспорта в режиме работы ниже порога](../pic/thr_bus_gui2.png)

Порог тот же, но теперь выбран режим «Работать, когда ниже порога». Шина экспортирует медь, когда её количество в сети меньше 128.
