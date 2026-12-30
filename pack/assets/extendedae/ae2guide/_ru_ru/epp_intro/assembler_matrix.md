---
navigation:
    parent: epp_intro/epp_intro-index.md
    title: "Сборочная матрица"
    icon: extendedae:assembler_matrix_frame
categories:
- extended devices
item_ids:
- extendedae:assembler_matrix_frame
- extendedae:assembler_matrix_wall
- extendedae:assembler_matrix_glass
- extendedae:assembler_matrix_pattern
- extendedae:assembler_matrix_crafter
- extendedae:assembler_matrix_speed
---

# Сборочная матрица

<Row>
<BlockImage id="extendedae:assembler_matrix_frame" p:formed="true" p:powered="true" scale="5"></BlockImage>
<BlockImage id="extendedae:assembler_matrix_wall" scale="5"></BlockImage>
<BlockImage id="extendedae:assembler_matrix_glass" scale="5"></BlockImage>
</Row>
<Row>
<BlockImage id="extendedae:assembler_matrix_pattern" scale="5"></BlockImage>
<BlockImage id="extendedae:assembler_matrix_crafter" scale="5"></BlockImage>
<BlockImage id="extendedae:assembler_matrix_speed" scale="5"></BlockImage>
</Row>

Сборочная матрица — многоблочная конструкция, которая объединяет <ItemLink id="ae2:molecular_assembler" /> и <ItemLink id="ae2:pattern_provider" />.
Если в МЭ-сети достаточно сопроцессоров изготовления (<ItemLink id="ae2:crafting_accelerator" />), матрица может выполнять много задач автокрафта одновременно и экономить каналы.

## Конструкция

<GameScene zoom="3" background="transparent" interactive={true}>
  <ImportStructure src="../structure/assembler_matrix.snbt"></ImportStructure>
</GameScene>

Матрица имеет форму прямоугольного параллелепипеда с рёбрами длиной от 3 до 7 блоков.
- Рёбра состоят из рамок сборочной матрицы.
- Грани состоят из стенок или стёкол сборочной матрицы.
- Внутри располагаются ядра шаблонов, создания и скорости.

Для работы сборочной матрицы нужно хотя бы одно ядро шаблонов и одно ядро создания.
Заполните матрицу целиком, не оставляя пустот.
Когда матрица собрана правильно и получает питание, линии на её рамках становятся синими.

## Ядра сборочной матрицы

У сборочной матрицы 3 вида ядер.

- Ядро шаблонов сборочной матрицы

Матрица берёт шаблоны только из ядер шаблонов. Каждое такое ядро добавляет 36 слотов для шаблонов.

- Ядро создания сборочной матрицы

Матрица распределяет поступившие задачи автокрафта между ядрами создания. Каждое ядро может выполнять 8 задач одновременно.

- Ядро скорости сборочной матрицы

Ядро скорости играет в сборочной матрице ту же роль, что и <ItemLink id="ae2:speed_card" /> в других устройствах. С 5 ядрами матрица работает на полной скорости.
Если установить больше 5 ядер, скорость дальше не вырастет.

## Интерфейс

Чтобы открыть интерфейс матрицы, нажмите ПКМ по собранной и работающей матрице.

![Интерфейс сборочной матрицы](../pic/assembler_matrix.png)

Здесь можно добавлять и искать шаблоны, а также смотреть, сколько задач автокрафта выполняется.
