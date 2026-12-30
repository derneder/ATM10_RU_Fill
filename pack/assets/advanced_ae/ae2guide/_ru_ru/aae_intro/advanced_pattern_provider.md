---
navigation:
  parent: aae_intro/aae_intro-index.md
  title: "Продвинутый МЭ-поставщик шаблонов"
  icon: advanced_ae:adv_pattern_provider
categories:
  - advanced devices
item_ids:
  - advanced_ae:adv_pattern_provider
  - advanced_ae:small_adv_pattern_provider
  - advanced_ae:adv_pattern_provider_part
  - advanced_ae:small_adv_pattern_provider_part
---
# Продвинутый МЭ-поставщик шаблонов

<Row gap="20">
<BlockImage id="advanced_ae:adv_pattern_provider" scale="8"></BlockImage>
<BlockImage id="advanced_ae:adv_pattern_provider" p:push_direction="up" scale="8"></BlockImage>
<GameScene zoom="8" background="transparent">
  <ImportStructure src="../structure/cable_app_part.snbt"></ImportStructure>
</GameScene>
</Row>

Продвинутый МЭ-поставщик шаблонов можно получить, улучшив обычный <ItemLink id="ae2:pattern_provider" />
или <ItemLink id="extendedae:ex_pattern_provider" />. Он позволяет для каждого ингредиента в шаблоне выбрать
грань, через которую тот поступит в машину. Это позволяет автоматизировать машины, которые принимают разные
ингредиенты с разных сторон, с помощью одного блока и без труб!

*Да-да, Mekanism, это про тебя.*

Чтобы воспользоваться этой возможностью, вставьте в поставщик <ItemLink id="advanced_ae:adv_processing_pattern" />.
Для этого поместите закодированный шаблон обработки в <ItemLink id="advanced_ae:adv_pattern_encoder" />
и заберите усовершенствованный шаблон.

Расширенная версия поставщика вмещает до 36 шаблонов.

![Интерфейс продвинутого МЭ-поставщика шаблонов](../pic/app_gui.png)
