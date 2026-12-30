---
navigation:
    parent: epp_intro/epp_intro-index.md
    title: "МЭ наполнитель"
    icon: extendedae:caner
categories:
- extended devices
item_ids:
- extendedae:caner
---

# МЭ наполнитель

<BlockImage id="extendedae:caner" scale="8"></BlockImage>

МЭ наполнитель заполняет ёмкости жидкостями, газами из Mekanism, маной из Botania и даже энергией!

В первый слот поместите то, чем нужно наполнить ёмкость, а во второй — саму ёмкость.

Устройству требуется питание. На одну операцию уходит 80 AE.

![Интерфейс МЭ наполнителя](../pic/caner_gui.png)

По умолчанию наполнитель работает только с жидкостями. Чтобы использовать другие ресурсы, установите соответствующее дополнение.

### Поддерживаемые дополнения
- Applied Flux
- Applied Mekanistics
- Applied Botanics Addon

## Автокрафт с МЭ наполнителем

Подключить питание и МЭ-сеть можно только сверху и снизу.

<GameScene zoom="6" background="transparent">
  <ImportStructure src="../structure/caner_example.snbt"></ImportStructure>
</GameScene>

Так выглядит простая схема с МЭ наполнителем. Получив ингредиенты из блока <ItemLink id="ae2:pattern_provider" />, наполнитель автоматически выталкивает заполненный предмет.

<GameScene zoom="6" background="transparent">
  <ImportStructure src="../structure/caner_auto.snbt"></ImportStructure>
</GameScene>

В шаблоне укажите только наполняющий ресурс и ёмкость. Ниже приведены два примера.

Наполнение ведра водой

![Шаблон для наполнения ведра водой](../pic/fill_water.png)

Зарядка энергетического планшета (требуется Applied Flux)

![Шаблон для зарядки энергетического планшета](../pic/fill_energy.png)


## Опустошение

Выберите «Режим опустошения», чтобы МЭ наполнитель извлекал ресурсы из ёмкостей. Поменяйте вход и выход в шаблоне местами.
