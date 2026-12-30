---
navigation:
  title: "Соединитель механизмов"
  icon: "machine_chainer"
  parent: extended_industrialization:machines.md
categories:
  - machines
item_ids:
  - extended_industrialization:machine_chainer
  - extended_industrialization:machine_chainer_relay
---

# Соединитель механизмов

<GameScene zoom="2" interactive={true} fullWidth={true}>
	<ImportStructure src="machine_chainer_example.nbt" />
	<IsometricCamera yaw="180" pitch="30" />
</GameScene>

<RecipeFor id="extended_industrialization:machine_chainer" />

Соединитель механизмов подключается к механизмам, бочкам и другим блокам с инвентарём и тегом
`#extended_industrialization:machine_chainer/linkable` по прямой на расстоянии до 64 блоков. Соединитель предоставляет
доступ ко всем подключённым инвентарям как к одному общему. Его можно ориентировать в любом направлении, в том числе
вверх и вниз.

Соединитель передаёт предметы, жидкости и энергию. Предел скорости передачи энергии равен 3× пропускной способности
одного кабеля того же уровня. Соединитель может обмениваться энергией только с механизмами того же напряжения.

## Реле соединителя механизмов

Реле можно подключить к соединителю. У реле нет собственного инвентаря, поэтому им удобно заполнять промежутки
в цепочке, где механизм не нужен.

<RecipeFor id="extended_industrialization:machine_chainer_relay" />
