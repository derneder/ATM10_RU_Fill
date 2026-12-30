---
navigation:
    parent: epp_intro/epp_intro-index.md
    title: "МЭ пороговый излучатель уровня"
    icon: extendedae:threshold_level_emitter
categories:
- extended devices
item_ids:
- extendedae:threshold_level_emitter
---

# МЭ пороговый излучатель уровня

<GameScene zoom="8" background="transparent">
  <ImportStructure src="../structure/cable_threshold_level_emitter.snbt"></ImportStructure>
</GameScene>

Излучатель работает как RS-триггер. Когда количество заданного предмета в сети падает ниже нижнего порога, он выключает редстоун-сигнал. Когда количество превышает верхний порог, он включает сигнал.

Допустим, нижний порог установлен на 100, а верхний — на 150.

Сначала сеть пуста и излучатель выключен.

Как только количество предметов становится больше 150, излучатель подаёт редстоун-сигнал.

Когда количество падает ниже 150, излучатель продолжает подавать сигнал.

Когда количество падает ниже 100, излучатель выключается.
