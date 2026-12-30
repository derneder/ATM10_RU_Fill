---
navigation:
  title: "Электрический маяк"
  icon: "electric_beacon"
  parent: extended_industrialization:machines.md
categories:
  - machines
item_ids:
  - extended_industrialization:electric_beacon
---

# Электрический маяк

<RecipeFor id="extended_industrialization:electric_beacon" />

Электрический маяк расходует зелья и накладывает их эффекты на всех игроков поблизости. Каждый эффект требует 256 EU/t.
Время работы маяка на одном зелье равно половине длительности самого короткого его эффекта. У большинства зелий
эффект всего один. Например, зелье стремительности на 8 минут даёт 4 минуты действия эффекта в зоне маяка при расходе
256 EU/t. Зелье черепашьей мощи на 40 секунд действует 20 секунд и требует 512 EU/t, поскольку даёт два эффекта:
замедление и сопротивление. Чтобы маяк работал непрерывно, наладьте автоматическую подачу зелий из
[пивоварни](brewery.md).

Дальность электрического маяка больше, чем у обычного. Она зависит от числа слоёв под маяком, без учёта стального
корпуса.

| Слои | Дальность |
|------|-----------|
| 1    | 30        |
| 2    | 50        |
| 3    | 70        |
| 4    | 90        |

<GameScene zoom="1.5" interactive={true} fullWidth={true}>
    <MultiblockShape controller="extended_industrialization:electric_beacon" />
    <MultiblockShape controller="extended_industrialization:electric_beacon" useBigShape={true} x="-9" y="2" z="-9" />
</GameScene>
