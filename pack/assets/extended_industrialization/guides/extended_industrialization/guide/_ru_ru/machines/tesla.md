---
navigation:
  title: "Тесла"
  icon: "tesla_coil"
  parent: extended_industrialization:machines.md
categories:
  - machines
item_ids:
  - extended_industrialization:tesla_calibrator
  - extended_industrialization:tesla_handheld_receiver
  - extended_industrialization:tesla_interdimensional_upgrade
  - extended_industrialization:tesla_coil
  - extended_industrialization:tesla_receiver
  - extended_industrialization:lv_tesla_receiver_hatch
  - extended_industrialization:mv_tesla_receiver_hatch
  - extended_industrialization:hv_tesla_receiver_hatch
  - extended_industrialization:ev_tesla_receiver_hatch
  - extended_industrialization:superconductor_tesla_receiver_hatch
  - extended_industrialization:tesla_tower
  - extended_industrialization:aluminum_tesla_winding
  - extended_industrialization:annealed_copper_tesla_winding
  - extended_industrialization:copper_tesla_winding
  - extended_industrialization:electrum_tesla_winding
  - extended_industrialization:superconductor_tesla_winding
---

# Тесла

Катушки и приёмники Теслы позволяют передавать энергию (EU) без проводов, расходуя часть энергии на работу сети.
В каждой сети Теслы может быть только один передатчик (катушка или башня Теслы). Число приёмников не ограничено.
У каждого передатчика свои дальность действия и расход энергии в режиме ожидания.

## Калибратор Теслы

Чтобы привязать приёмники к передатчику, возьмите калибратор Теслы в руку, наведитесь на передатчик и нажмите
**<KeyBind id="key.sneak" />** + **<KeyBind id="key.use" />**. Затем наведитесь на нужный приёмник и нажмите
**<KeyBind id="key.use" />**, держа калибратор в руке.

<RecipeFor id="extended_industrialization:tesla_calibrator" />

## Передатчики Теслы

Передатчик служит источником энергии в сети Теслы.

Напряжение передатчика и приёмника должно точно совпадать. Например, если в катушку Теслы установлен
усовершенствованный корпус механизма, она сможет передавать энергию приёмнику с таким же корпусом. Приёмник
без корпуса энергию от неё не получит.

Расход катушки Теслы в режиме ожидания (EU/t) зависит от того, установлен ли корпус и на какое напряжение он рассчитан.

<RecipeFor id="extended_industrialization:tesla_coil" />

Напряжение башни Теслы зависит от установленных энергетических шлюзов ввода.

Расход башни Теслы в режиме ожидания (EU/t), предел передачи и дальность зависят от установленных обмоток.
Характеристики каждой обмотки указаны в её подсказке.

<Row>
	<GameScene zoom="0.75" interactive={true} fullWidth={false}>
		<MultiblockShape controller="extended_industrialization:tesla_tower" />
	</GameScene>
	<RecipeFor id="extended_industrialization:tesla_tower" />
</Row>

## Приёмники Теслы

Приёмники Теслы получают энергию от привязанного передатчика.

Приёмник Теслы накапливает полученную энергию и отдаёт её через выходную сторону. Энергию также можно забирать
кабелем, как и у других блоков с выходом энергии.

<RecipeFor id="extended_industrialization:tesla_receiver" />

Приёмный шлюз Теслы получает энергию так же, как обычный приёмник Теслы, и одновременно служит энергетическим шлюзом
ввода мультиблока. Он заменяет связку из отдельного приёмника и шлюза, в который тот подаёт энергию.

<RecipeFor id="extended_industrialization:lv_tesla_receiver_hatch" />
