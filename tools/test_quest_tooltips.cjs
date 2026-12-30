// Exercise the client script offline. No Minecraft libraries or live item stacks needed.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')

const root = path.join(__dirname, '..')
const script = process.argv[2] || path.join(root, 'localization/atm10-8.8/bukvar_quest_tooltips.js')
const lang = process.argv[3] || path.join(root, 'pack/assets/bukvar_quests/lang')
const read = file => fs.readFileSync(file, 'utf8')
const en = JSON.parse(read(path.join(lang, 'en_us.json')))
const ru = JSON.parse(read(path.join(lang, 'ru_ru.json')))

class List extends Array {
  size() { return this.length }
  get(i) { return this[i] }
  set(i, value) { this[i] = value }
}

class TextLine {
  constructor(text, style = 'default') {
    this.text = text
    this.style = style
    this.letters = new List()
  }
  append(line) { this.letters.push(line); return this }
  getSiblings() { return this.letters }
  getString() { return this.text + this.letters.map(line => line.getString()).join('') }
  getStyle() { return this.style }
  setStyle(style) { this.style = style; return this }
}

let language
const targets = new Map()
const listeners = new Map()
const context = vm.createContext({
  ItemEvents: {
    modifyTooltips: setup => setup({
      modify: (id, apply) => apply({ dynamic: key => targets.set(id, key) })
    }),
    dynamicTooltips: (key, fn) => listeners.set(key, fn)
  },
  Text: {
    literal: text => new TextLine(text),
    translatableWithFallback: (key, fallback) => {
      assert.equal(en[key], fallback)
      return new TextLine(language[key] ?? fallback)
    }
  }
})
vm.runInContext(read(script), context)
const names = vm.runInContext('bukvarQuestNames', context)
const tested = new Set()
const lore = 'bukvar.quests.lore.sword_of_alfredgg'
for (const [id, mapping] of Object.entries(names)) {
  const handler = listeners.get(targets.get(id))
  assert.equal(typeof handler, 'function')
  for (const [original, key] of Object.entries(mapping)) {
    assert.equal(en[key], original)
    tested.add(key)
    const rainbow = original === 'Rainbow Furnace'
    const sword = original === 'Sword of AlfredGG'
    const title = new TextLine(rainbow ? '' : original, 'title')
    if (rainbow) Array.from(original).forEach((ch, index) => title.append(new TextLine(ch, index)))
    const item = Object.freeze({ id, getHoverName: () => title })
    const extra = new TextLine(en[lore], 'purple')
    const before = JSON.stringify(title)
    for (language of [en, {}, ru]) {
      const lines = new List(title, extra)
      handler({ item, lines })
      assert.equal(lines.get(0).getString(), language[key] ?? original)
      assert.equal(lines.get(0).getStyle(), 'title')
      assert.equal(lines.get(1).getString(), sword && language === ru ? ru[lore] : en[lore])
      assert.equal(lines.get(1).getStyle(), 'purple')
      if (sword) tested.add(lore)
      if (language !== ru) assert.equal(lines.get(0), title)
      if (rainbow && language === ru) {
        const letters = lines.get(0).getSiblings()
        assert.equal(letters.size(), ru[key].length)
        letters.forEach((letter, i) => assert.equal(letter.getStyle(), Math.floor(i * original.length / ru[key].length)))
      }
      assert.equal(JSON.stringify(title), before)
    }
    for (const other of ['Different name', 'constructor', '__proto__']) {
      const different = new TextLine(other)
      const lines = new List(different, extra)
      handler({ item: { id, getHoverName: () => different }, lines })
      assert.equal(lines.get(0), different)
      assert.equal(lines.get(1), extra)
      const otherItem = new List(title)
      handler({ item: { id, getHoverName: () => different }, lines: otherItem })
      assert.equal(otherItem.get(0), title)
    }
    handler({ item, lines: new List() })
  }
}
assert.deepEqual(tested, new Set(Object.keys(en).filter(key => !key.startsWith('bukvar.quests.hover.'))))
console.log('Verified', tested.size, 'tooltip keys on', targets.size, 'item types in Russian, English and fallback mode')
