---
navigation:
  parent: enderdrives_intro/enderdrives_intro-index.md
  title: Предметная ячейка эндер хранения
  icon: enderdrives:ender_disk_1k
categories:
  - enderdrives
item_ids:
  - enderdrives:ender_disk_1k
  - enderdrives:ender_disk_4k
  - enderdrives:ender_disk_16k
  - enderdrives:ender_disk_64k
  - enderdrives:ender_disk_256k
  - enderdrives:ender_disk_creative
  - enderdrives:ender_fluid_disk_1k
  - enderdrives:ender_fluid_disk_4k
  - enderdrives:ender_fluid_disk_16k
  - enderdrives:ender_fluid_disk_64k
  - enderdrives:ender_fluid_disk_256k
  - enderdrives:ender_fluid_disk_creative
---

# Эндер-диски

Эндер-диски позволяют синхронизировать содержимое хранилища по частоте между МЭ-системами, измерениями и даже между разными игроками.

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_disk_1k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_disk_1k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_disk_4k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_disk_4k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_disk_16k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_disk_16k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_disk_64k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_disk_64k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_disk_256k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_disk_256k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_fluid_disk_1k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_fluid_disk_1k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_fluid_disk_4k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_fluid_disk_4k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_fluid_disk_16k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_fluid_disk_16k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_fluid_disk_64k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_fluid_disk_64k" />
  </Column>
</Row>

<Row gap="10">
  <Column>
    <ItemImage id="enderdrives:ender_fluid_disk_256k" />
  </Column>
  <Column>
    <ItemLink id="enderdrives:ender_fluid_disk_256k" />
  </Column>
</Row>


---

## Принцип работы
У каждого эндер-диска можно настроить частоту, область действия и режим.

- **Частота** связывает диски с одним хранилищем.
- **Область действия** определяет, кто может получить доступ к хранилищу. Доступные варианты — «Глобальный», «Частный» и «Группа».
- **Режим** определяет, в каком направлении перемещаются предметы. Доступные варианты — «Двунаправленный», «Только вход» и «Только выход».

Все диски с одинаковой частотой и областью действия обращаются к **одному виртуальному хранилищу**, где бы они ни находились.

---

## Ограничение по видам
Вместимость эндер-диска ограничена числом видов предметов. Предметов каждого вида можно хранить до 2^63 - 1, то есть 9 223 372 036 854 775 807. Чем больше предметов хранится на этой частоте, тем выше энергопотребление диска.

**Внимание! При тестировании команда `/enderdrives autobenchmark` очищает хранилище на выбранной частной частоте. Используйте для теста пустую частоту.**

У каждого сервера свой предел числа видов, при котором начнутся проблемы с производительностью. Чтобы измерить его, установите в МЭ-сети диск с областью действия «Частный» и выберите на нём частоту для теста. Во время проверки держите терминал этой сети открытым. Тест продолжится, пока TPS не упадёт ниже 18. Это может занять несколько минут.

В моих тестах предел составил в среднем около 275 000 видов. Разделим это число на вместимость одного диска. Получится 275 000 / 255 ≈ 1078 дисков. Чтобы дойти до этого предела, мне пришлось бы заполнить 107,8 МЭ-накопителя эндер-дисками на 256k и исчерпать лимит видов на каждом диске. На других серверах рекомендуемый предел бывает как выше, так и ниже. В одном мире этот предел общий для всех, кто пользуется эндер-дисками.

---

## Режимы передачи
Для каждого диска можно выбрать один из трёх **режимов передачи**:

- ![Значок двунаправленного режима](../pic/transport_bidirectional_alt.png) **Двунаправленный** _(по умолчанию)_\
  Как и в обычном МЭ-накопителе, предметы можно свободно помещать в хранилище и извлекать из него.

- ![Значок режима «Только вход»](../pic/transport_input_alt.png) **Только вход**\
  Предметы можно только помещать в хранилище. Этот режим подходит для входных буферов и синхронизации входящих потоков.

- ![Значок режима «Только выход»](../pic/transport_output_alt.png) **Только выход**\
  Предметы можно только извлекать из хранилища. Этот режим подходит для выходных буферов и доступа только для чтения.

---

## Область действия и доступ

**Область действия** определяет, кто может пользоваться хранилищем:

- **Глобальный** _(по умолчанию)_\
  Хранилище открыто для всех игроков, выбравших ту же частоту и область действия.

- **Частный**\
  Хранилище привязано к вашему UUID. Создавать диски с доступом к этой частоте можете только вы, но пользоваться хранилищем через вашу МЭ-систему могут и другие её пользователи.

- **Группа**\
  Хранилище доступно вашей команде в FTB Teams. Любой участник команды может создать диск с доступом к той же частоте.
