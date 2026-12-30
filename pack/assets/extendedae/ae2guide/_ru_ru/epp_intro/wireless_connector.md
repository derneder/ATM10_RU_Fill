---
navigation:
    parent: epp_intro/epp_intro-index.md
    title: "МЭ беспроводной соединитель"
    icon: extendedae:wireless_connect
categories:
- extended devices
item_ids:
- extendedae:wireless_connect
- extendedae:wireless_tool
---

# МЭ беспроводной соединитель

<Row gap="20">
<BlockImage id="extendedae:wireless_connect" scale="6"></BlockImage>
<ItemImage id="extendedae:wireless_tool" scale="6"></ItemImage>
</Row>

МЭ беспроводной соединитель связывает две сети по тому же принципу, что и <ItemLink id="ae2:quantum_link" />. У соединителя ограниченная дальность, и оба конца связи должны находиться в одном измерении. Каждый соединитель поддерживает связь только с одним другим устройством. Если нужны связи между несколькими точками, используйте <ItemLink id="extendedae:wireless_hub" />.

## Связывание беспроводных соединителей

Возьмите беспроводной инструмент настройки и поочерёдно нажмите им по двум соединителям, которые хотите связать.

Чтобы сбросить текущую привязку инструмента настройки, присядьте и щёлкните им.

Когда связь установлена, текстура МЭ беспроводного соединителя меняется.

Несвязанные МЭ беспроводные соединители

<GameScene zoom="5" background="transparent">
  <ImportStructure src="../structure/wireless_connector_off.snbt"></ImportStructure>
</GameScene>

Связанные МЭ беспроводные соединители

<GameScene zoom="5" background="transparent">
  <ImportStructure src="../structure/wireless_connector_on.snbt"></ImportStructure>
</GameScene>

## Цвет

Беспроводные соединители можно окрашивать, как и кабели. К окрашенному соединителю можно подключить только кабели и соединители того же цвета.

Чтобы окрасить соединитель, вам понадобится <ItemLink id="ae2:color_applicator" />.

Вот один из вариантов подключения беспроводных соединителей.

<GameScene zoom="3" background="transparent" interactive={true}>
  <ImportStructure src="../structure/wireless_connector_setup.snbt"></ImportStructure>
</GameScene>

## Потребление энергии

Чем дальше МЭ беспроводные соединители друг от друга, тем больше энергии они расходуют. Расход растёт нелинейно и на большом расстоянии может стать очень высоким.

Для экономии энергии используйте энергетические карты (<ItemLink id="ae2:energy_card" />). Каждая карта снижает расход энергии на 10%.
