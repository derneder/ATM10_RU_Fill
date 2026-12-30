---
navigation:
  parent: appflux/appflux-index.md
  title: "Флюсовый приёмник"
  icon: appflux:flux_accessor
categories:
- flux accessor
item_ids:
- appflux:flux_accessor
- appflux:part_flux_accessor
---
# Флюсовый приёмник

<Row>
<BlockImage id="appflux:flux_accessor" scale="8"></BlockImage>
<GameScene zoom="8" background="transparent">
  <ImportStructure src="../structure/flux_accessor.snbt"></ImportStructure>
</GameScene>
</Row>

Флюсовый приёмник позволяет подавать энергию в МЭ-сеть и получать её из сети. По умолчанию скорость приёма
и выдачи энергии не ограничена. Ограничения можно задать в настройках Applied Flux.

У приёмника два режима работы: обычный и быстрый. В быстром режиме он выдаёт энергию каждый тик. При большой
нагрузке это может вызывать задержки. В обычном режиме выдача зависит от запаса энергии в подключённом
устройстве, поэтому задержек не возникает.

* Важно: приёмник работает с энергией FE, которая хранится в [ячейках хранения FE](./flux_cells.md).
  [Энергохранилища AE2](ae2:items-blocks-machines/energy_cells.md) питают саму МЭ-сеть.
