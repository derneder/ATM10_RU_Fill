---
navigation:
  parent: aae_intro/aae_intro-index.md
  title: "Комплект квантовой брони"
  icon: advanced_ae:quantum_helmet
categories:
  - advanced items
item_ids:
  - advanced_ae:quantum_helmet
  - advanced_ae:quantum_chestplate
  - advanced_ae:quantum_leggings
  - advanced_ae:quantum_boots
  - advanced_ae:quantum_upgrade_base
  - advanced_ae:walk_speed_card
  - advanced_ae:sprint_speed_card
  - advanced_ae:step_assist_card
  - advanced_ae:jump_height_card
  - advanced_ae:lava_immunity_card
  - advanced_ae:flight_card
  - advanced_ae:water_breathing_card
  - advanced_ae:auto_feeding_card
  - advanced_ae:auto_stock_card
  - advanced_ae:magnet_card
  - advanced_ae:hp_buffer_card
  - advanced_ae:evasion_card
  - advanced_ae:regeneration_card
  - advanced_ae:strength_card
  - advanced_ae:attack_speed_card
  - advanced_ae:luck_card
  - advanced_ae:reach_card
  - advanced_ae:swim_speed_card
  - advanced_ae:night_vision_card
  - advanced_ae:flight_drift_card
  - advanced_ae:recharging_card
  - advanced_ae:portable_workbench_card
  - advanced_ae:pick_craft_card
---
# Комплект квантовой брони

<Row gap="10">
<ItemImage id="advanced_ae:quantum_helmet" components="ae2:stored_energy=2.0E8d" scale="4"></ItemImage>
<ItemImage id="advanced_ae:quantum_chestplate" components="ae2:stored_energy=3.0E8d" scale="4"></ItemImage>
<ItemImage id="advanced_ae:quantum_leggings" components="ae2:stored_energy=2.5E8d" scale="4"></ItemImage>
<ItemImage id="advanced_ae:quantum_boots" components="ae2:stored_energy=2.0E8d" scale="4"></ItemImage>
</Row>

<ItemGrid>
<ItemIcon id="advanced_ae:quantum_helmet" components="ae2:stored_energy=2.0E8d"></ItemIcon>
<ItemIcon id="advanced_ae:quantum_chestplate" components="ae2:stored_energy=3.0E8d"></ItemIcon>
<ItemIcon id="advanced_ae:quantum_leggings" components="ae2:stored_energy=2.5E8d"></ItemIcon>
<ItemIcon id="advanced_ae:quantum_boots" components="ae2:stored_energy=2.0E8d"></ItemIcon>
</ItemGrid>

Задумывались ли вы, каково это — носить на себе МЭ-сеть? Квантовая броня — высокотехнологичный и неприметный
костюм, который подключается к сети AE2 и даёт доступ к её возможностям на ходу. Броня работает на энергии
и защищает примерно как незеритовая. Из своего запаса энергии она создаёт щит, который поглощает значительную
часть урона. Ботинки защищают от урона при падении, а нагрудник может снять штраф к скорости добычи
в полёте. По-настоящему возможности костюма раскрываются с картами улучшений!

<br/>

## Привязка брони к сети

Каждый элемент брони можно привязать к сети отдельно. Для этого поместите его в подходящий слот устройства
<ItemLink id="ae2:wireless_access_point" />. Доступные возможности зависят от элемента брони и установленных
карт улучшений. Подробнее о них рассказано ниже. Чтобы эти возможности работали, оставайтесь в радиусе
действия точки доступа, к которой привязана броня.

<br/>

## Установка улучшений

Чтобы установить улучшения, наденьте нужные элементы брони и откройте меню «Конфигурация квантовой брони»
горячей клавишей (по умолчанию N).

![Меню настройки квантовой брони](../pic/quantum_armor_config.png)

В этом меню вы можете установить или снять карты улучшений, включить или выключить их эффекты и изменить
настройки тех карт, у которых они есть.

<br/>

## Базовая карта квантового улучшения

<ItemImage id="advanced_ae:quantum_upgrade_base" scale="2"></ItemImage>

Сама по себе <ItemLink id="advanced_ae:quantum_upgrade_base" /> не даёт никаких эффектов. Она служит
компонентом для изготовления всех карт улучшений.

<br/>

## Карта автоматического питания

<ItemImage id="advanced_ae:auto_feeding_card" scale="2"></ItemImage>

<ItemLink id="advanced_ae:auto_feeding_card" /> позволяет выбрать, какой едой броня будет вас кормить.
Перетащите нужные предметы в слоты фильтра. Если броня привязана к МЭ-сети, она будет искать в сети
выбранную еду и кормить вас, когда вы проголодаетесь.

<br/>

## Карта автозапаса

<ItemImage id="advanced_ae:auto_stock_card" scale="2"></ItemImage>

Чтобы <ItemLink id="advanced_ae:auto_stock_card" /> работала, привяжите элемент брони к сети AE2 и оставайтесь
в радиусе действия точки доступа. Карта поддерживает заданное количество выбранных предметов в вашем
инвентаре. Для каждой позиции можно задать запас больше одной стопки, чтобы предметы всегда занимали несколько слотов.

<br/>

## Карты скорости

<Row gap="10">
<ItemImage id="advanced_ae:walk_speed_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:sprint_speed_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:swim_speed_card" scale="2"></ItemImage>
</Row>

* <ItemLink id="advanced_ae:walk_speed_card" />
* <ItemLink id="advanced_ae:sprint_speed_card" />
* <ItemLink id="advanced_ae:swim_speed_card" />

Эти карты меняют скорость передвижения. У каждой карты можно настроить нужную скорость. Настройки также влияют
на передвижение крадучись и в полёте. Если на вас уже действуют другие эффекты ускорения, с помощью этих карт
можно снизить скорость, чтобы было легче управлять движением.

<br/>

## Карты прыжка и шага

<Row gap="10">
<ItemImage id="advanced_ae:jump_height_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:step_assist_card" scale="2"></ItemImage>
</Row>

* <ItemLink id="advanced_ae:jump_height_card" />
* <ItemLink id="advanced_ae:step_assist_card" />

Эти карты позволяют настроить высоту прыжка или высоту препятствий, на которые вы можете шагнуть без прыжка.

<br/>

## Карты полёта

<Row gap="10">
<ItemImage id="advanced_ae:flight_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:flight_drift_card" scale="2"></ItemImage>
</Row>

### Карта полёта

<ItemLink id="advanced_ae:flight_card" /> даёт возможность летать как в творческом режиме. Скорость полёта
настраивается ползунком в интерфейсе. Прибавки от карт скорости ходьбы и бега суммируются с прибавкой
к скорости полёта.

### Карта улучшенного полёта

<ItemLink id="advanced_ae:flight_drift_card" /> работает только вместе с картой полёта. Она добавляет
ползунок для настройки инерции полёта. Чем ниже значение, тем быстрее вы останавливаетесь. При значении 0
вы останавливаетесь мгновенно.

<br/>

## Карта зарядки

<ItemImage id="advanced_ae:recharging_card" scale="2"></ItemImage>

<ItemLink id="advanced_ae:recharging_card" /> позволяет заряжать надетый элемент брони по беспроводной
связи. Для этого привяжите его к МЭ-сети и оставайтесь в радиусе действия точки доступа. Если установить
карту в нагрудник, она будет также заряжать предметы в инвентаре.

<br/>

## Карта переносного верстака

<ItemImage id="advanced_ae:portable_workbench_card" scale="2"></ItemImage>

<ItemLink id="advanced_ae:portable_workbench_card" /> встраивает в квантовую броню переносной верстак для ячеек.
Чтобы открыть его, нажмите назначенную горячую клавишу. Он работает так же, как обычный верстак для ячеек.

<br/>

## Карта запроса изготовления

<ItemImage id="advanced_ae:pick_craft_card" scale="2"></ItemImage>

<ItemLink id="advanced_ae:pick_craft_card" /> добавляет горячую клавишу для запроса изготовления блока,
на который вы смотрите. Для этого броня должна быть привязана к сети, а в сети должен быть шаблон
изготовления выбранного блока. После нажатия клавиши появится окно, в котором нужно указать количество.
Дальше запрос выполняется так же, как обычный запрос автокрафта.

<br/>

## Карты с дополнительными возможностями

<Row gap="10">
<ItemImage id="advanced_ae:night_vision_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:lava_immunity_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:water_breathing_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:magnet_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:camo_card" scale="2"></ItemImage>
</Row>

* <ItemLink id="advanced_ae:night_vision_card" />
* <ItemLink id="advanced_ae:lava_immunity_card" />
* <ItemLink id="advanced_ae:water_breathing_card" />
* <ItemLink id="advanced_ae:magnet_card" />
* <ItemLink id="advanced_ae:camo_card" />

Эти карты дают разные преимущества, в том числе защиту от некоторых видов урона и ночное видение.
У карты магнита есть отдельное окно настроек, в котором можно указать, какие предметы подбирать или
игнорировать, а также задать радиус действия.

<br/>

## Карты защиты

<Row gap="10">
<ItemImage id="advanced_ae:hp_buffer_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:regeneration_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:evasion_card" scale="2"></ItemImage>
</Row>

* <ItemLink id="advanced_ae:hp_buffer_card" />
* <ItemLink id="advanced_ae:regeneration_card" />
* <ItemLink id="advanced_ae:evasion_card" />

Карта буфера HP увеличивает максимальный запас здоровья, а карта регенерации ускоряет его восстановление.
Карта уклонения даёт шанс полностью избежать урона от любого источника.

<br/>

## Боевые карты

<Row gap="10">
<ItemImage id="advanced_ae:strength_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:attack_speed_card" scale="2"></ItemImage>
</Row>

* <ItemLink id="advanced_ae:strength_card" />
* <ItemLink id="advanced_ae:attack_speed_card" />

Эти карты увеличивают урон и скорость атак.

<br/>

## Карты характеристик

<Row gap="10">
<ItemImage id="advanced_ae:luck_card" scale="2"></ItemImage>
<ItemImage id="advanced_ae:reach_card" scale="2"></ItemImage>
</Row>

* <ItemLink id="advanced_ae:luck_card" />
* <ItemLink id="advanced_ae:reach_card" />

Эти карты дают прямые прибавки к характеристикам: удача улучшает шансы получить ценную добычу, а дальность
взаимодействия позволяет дотянуться до более далёких блоков. Дальность можно настроить.

<br/>

## Что дальше

Это первая версия комплекта. Для него запланировано ещё много возможностей, так что следите за обновлениями!
