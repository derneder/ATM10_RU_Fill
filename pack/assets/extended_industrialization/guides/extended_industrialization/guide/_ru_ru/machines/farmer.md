---
navigation:
  title: "Фермер"
  icon: "steam_farmer"
  parent: extended_industrialization:machines.md
categories:
  - machines
item_ids:
  - extended_industrialization:steam_farmer
  - extended_industrialization:electric_farmer
---

# Фермер

<Row>
	<RecipeFor id="extended_industrialization:steam_farmer" />
	<RecipeFor id="extended_industrialization:electric_farmer" />
</Row>

Фермер выполняет сельскохозяйственные работы: вспахивает и увлажняет почву, сажает и удобряет растения, собирает
урожай и рубит деревья. Используйте только подходящие операции. Например, при выращивании деревьев вспашка и
увлажнение почвы не нужны.

Для работы фермеру нужна энергия. Паровому фермеру требуется пар из расчёта 32 EU/t, электрическому — 64 EU/t.

Землю в составе мультиблока можно заменить любым блоком с тегом
`#extended_industrialization:farmer_dirt`.

## Операции

### Вспашка почвы

Если включить вспашку в настройках формы мультиблока, фермер превратит блоки земли в грядки, как при использовании мотыги.

### Увлажнение почвы

Если подавать воду через входной шлюз, фермер будет поддерживать все грядки увлажнёнными. Размещать воду рядом с ними
при этом не нужно.

### Посадка

Поместите посадочный материал во входной шлюз, и фермер посадит его на подходящих блоках в зоне работы. Сажать можно
только предметы с тегом `#extended_industrialization:farmer_plantable`.

### Удобрение

Удобрять растения может только электрический фермер. Если подать во входной шлюз подходящее жидкое удобрение
(см. EMI), фермер обработает растения в зоне работы. Удобрение действует подобно костной муке и подходит даже
для растений, на которые костная мука обычно не действует, например для кактусов и сахарного тростника.

### Сбор урожая

Когда растение полностью вырастает (например, пшеница созревает или саженец превращается в дерево), фермер ломает
его и помещает добычу в выходной шлюз, если там достаточно места.

Предметы с тегом `#extended_industrialization:farmer_voidable` попадают в выходные шлюзы с низким приоритетом.
Если при сборе урожая для них нет места, фермер их уничтожает. К таким предметам относятся, например,
<ItemLink id="minecraft:stick" /> и <ItemLink id="minecraft:apple" />. Поэтому вы можете закрепить за выходными
слотами только брёвна и саженцы, не отводя место под побочные предметы.

## Паровой фермер

<GameScene zoom="1" interactive={true} fullWidth={true}>
    <MultiblockShape controller="extended_industrialization:steam_farmer" />
    <MultiblockShape controller="extended_industrialization:steam_farmer" useBigShape={true} x="-10" z="-10" />
</GameScene>

## Электрический фермер

<GameScene zoom="1" interactive={true} fullWidth={true}>
    <MultiblockShape controller="extended_industrialization:electric_farmer" />
    <MultiblockShape controller="extended_industrialization:electric_farmer" useBigShape={true} x="-12" z="-12" />
</GameScene>
