// Writes random JavaScript from the grammar. Odd seeds are wild: they add no protective parentheses
// and ignore early errors, so most are invalid. Even seeds are tame: they track what the context
// allows, so most are valid. The reference parser decides which are which.
export function random(seed) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const pick = list => list[Math.floor(next() * list.length)];
  return { next, pick, chance: p => next() < p, count: n => Math.floor(next() * (n + 1)) };
}

const NAMES = ['a', 'b', 'x', 'async', 'of', 'let', 'get', 'set', 'static', 'await', 'yield', 'as', 'from', 'using', 'type',
  'arguments', 'eval', '\\u0061b', 'π', 'constructor', 'undefined'];
const PLAIN = ['a', 'b', 'c', 'x', 'y', 'f'];
// Tame class members leave out the last seven, which spell `constructor`, `prototype` or an octal.
const KEYS = ['a', 'b', 'get', 'set', 'async', 'static', 'if', 'new', 'class', '__proto__', '"s"', '1', '.5', '2n', '"\\x5f_proto__"', "'__\\prot\\\no\\u{5f}_'",
  'constructor', '"constructor"', '"\\x63onstructor"', "'constr\\165ctor'", '"\\constructo\\x72"', '"prototyp\\x65"', '"\\01"'];
const LITERALS = ['0', '1', '1.5', '.5', '1e3', '0x1F', '0b1', '0o7', '1_000', '5n', '"s"', "'q\\n'", '"\\u{61}"', 'true', 'null', 'this',
  '/x!/g', '/[/]/', '/=a/', '/a\\/b/u', '``', '`t`', '017', '"\\1"', '`\\u`'];
const BINARY = ['+', '-', '*', '/', '%', '**', '<', '>', '<=', '>=', '==', '!=', '===', '!==', '<<', '>>', '>>>', '&', '|', '^', '&&', '||', '??', ' in ', ' instanceof ', ','];
const ASSIGN = ['=', '=', '=', '+=', '-=', '*=', '/=', '%=', '**=', '<<=', '>>=', '>>>=', '&=', '|=', '^=', '&&=', '||=', '??='];
const UNARY = ['!', '~', '+', '-', '++', '--', 'typeof ', 'void ', 'delete ', 'await ', 'new ', 'yield ', 'yield* '];

export function program(seed, module, jsx = false) {
  const r = random(seed);
  const { pick, chance, count } = r;
  const wild = seed % 2 === 1;
  let budget = 60;
  // What the code around the current point allows.
  let scope = { function: false, loop: false, async: module, generator: false };
  const within = (changes, make) => {
    const outer = scope;
    scope = { ...scope, ...changes };
    const text = make();
    scope = outer;
    return text;
  };
  const many = (n, make, separator) => Array.from({ length: count(n) }, () => make()).join(separator);
  const name = () => (chance(wild ? 0.85 : 0.98) ? pick(PLAIN) : pick(NAMES));
  // Tame bindings never clash.
  let fresh = 0;
  const bound = () => (wild || chance(0.02) ? name() : `v${fresh++}`);
  const gap = () => (chance(0.9) ? '' : pick([' ', '\n', '/* c */', '// c\n', '/*\n*/', '\u2028']));
  const end = () => pick(wild ? [';', ';', '\n', '\n', ' ', ''] : [';', ';', ';', '\n']);
  const literal = () => pick(wild ? LITERALS : LITERALS.slice(0, -3));
  // An operand, a target and a whole function, which tame seeds keep valid.
  const operand = () => (wild ? expr() : pick([name, literal, () => `(${expr()})`, () => `${name()}.a[${expr()}]`, () => `${name()}(${expr()})`, expr])());
  const target = () => (wild ? expr() : pick([name, () => `${name()}.a`, () => `${name()}[${expr()}]`])());
  const callable = (async, generator, make) => within({ function: true, loop: false, async, generator }, make);
  const block = () => `{${gap()}${many(3, statement, '')}}`;
  // Defaults that mix words parameters refuse with functions that allow them for their own code.
  function tricky() {
    const word = () => pick(['yield', 'yield a', 'await', 'await a', 'arguments']);
    const own = () => pick([
      () => functionText(false), () => arrow().trimStart(), () => `function ${word().slice(0, 5)}() {}`, () => `async function () { ${word()} }`,
      () => `function* () { ${word()} }`, () => `class { ${key()}() { ${word()} } }`, () => `{ ${key()}() {}, ${key()}: ${word()} }`, () => `\`\${${word()}}\``, () => `(${word()})`, () => `async (${word()})`,
    ])();
    return `[${[chance(0.6) ? word() : own(), own(), chance(0.3) ? word() : own()].join(', ')}]`;
  }

  // A list of bindings, where only a wild one puts the rest element or its default out of place.
  const bindings = holes => {
    const item = () => (holes && chance(0.15) ? '' : binding() + (chance(0.2) ? ` = ${wild && chance(0.4) ? tricky() : expr()}` : ''));
    const rest = chance(0.15) ? `...${binding()}` : '';
    if (wild && chance(0.1)) return `${rest} = ${expr()}, ${item()}`;
    return [...Array.from({ length: count(3) }, item), rest].filter(Boolean).join(', ') + (!rest && chance(0.05) ? ',' : '');
  };
  const params = () => `(${bindings(false)})`;

  function key() {
    return chance(0.8) ? pick(wild ? KEYS : KEYS.slice(0, -7)) : `[${expr()}]`;
  }

  function binding() {
    if (--budget < 0 || chance(0.7)) return bound();
    if (chance(0.5)) return `[${bindings(true)}]`;
    return `{${many(3, () => pick([
      bound, () => `${bound()} = ${expr()}`, () => `${key()}: ${binding()}`, ...(wild ? [() => `...${name()}`] : []),
    ])(), ', ')}}`;
  }

  function method(inClass) {
    const modifier = pick(wild || !inClass ? ['', '', '', 'get ', 'set ', 'async ', '*', 'async *', inClass ? 'static ' : ''] : ['', '', 'static ', 'static get ', 'static async ', 'static *']);
    const tameParams = modifier === 'get ' ? '()' : modifier === 'set ' ? `(${name()})` : null;
    return `${modifier}${inClass && chance(0.1) ? '#p' : key()}${gap()}${
      (wild ? null : tameParams) ?? callable(false, false, params)} ${callable(modifier.startsWith('async'), modifier.includes('*'), block)}`;
  }

  function classTail() {
    const base = chance(0.3) ? ` extends ${operand()}` : '';
    const member = () => pick([
      () => method(true), () => `${chance(0.3) ? 'static ' : ''}${chance(0.2) ? '#p' : key()}${chance(0.6) ? ` = ${callable(false, false, expr)}` : ''}${end()}`,
      () => `static ${within({ function: false, loop: false, async: false, generator: false }, block)}`, () => ';',
    ])();
    return `${base} {${many(3, member, chance(0.5) ? '\n' : ' ')}}`;
  }

  function unary() {
    const allowed = wild ? UNARY : [...UNARY.slice(0, 4), ...UNARY.slice(6, 8), ...(scope.async ? ['await '] : [])];
    if (!wild && scope.generator && chance(0.3)) return `(yield${pick([' ', '* '])}${expr()})`;
    return pick(allowed) + operand();
  }

  function arrow() {
    const async = chance(0.2);
    return `${async ? 'async ' : ''}${callable(false, false, () => (chance(0.5) ? bound() : params()))}${wild ? gap() : ''} => ${
      callable(async, false, () => (chance(0.6) ? expr() : block()))}`;
  }

  function functionText(named) {
    const [async, generator] = [chance(0.2), chance(0.3)];
    return `${async ? 'async ' : ''}function ${generator ? '*' : ''}${named || chance(0.4) ? bound() : ''}${
      callable(false, false, params)} ${callable(async, generator, block)}`;
  }

  // Operators without parentheses, so that precedence and grouping show in the tree.
  function chain() {
    const operators = BINARY.filter(op => op !== '??');
    return Array.from({ length: 2 + count(4) }, () => `${name()} ${pick(chance(0.2) ? ['**'] : operators)} `).join('') + name();
  }

  function element() {
    if (--budget < 0) return '<a/>';
    // Hyphens can repeat, and anything that continues a name can follow one.
    const odd = () => `a${Array.from({ length: 1 + count(4) }, () => pick(['-', '-', '--', '1', 'b', '\u0661', '\u0300', '\u00b7', '\u200c', '\u{20bb7}', '\u{e0100}', ...(wild ? ['-\\u0031'] : [])])).join('')}`;
    const word = () => pick(['a', 'b-c', 'if', 'x', 'd:e', 'Menu.Item', 'b-2', odd(), odd()]);
    const space = () => pick(['', '', ' ', '\n', wild ? '/* c */' : ' ']);
    const holder = () => `{${gap()}${expr()}}`;
    const value = () => pick([() => pick(['"\\"', "'\n>{'", '""']), holder, holder, element])();
    const attribute = () => ` ${pick([
      () => word().replace('.', ':'), () => `${word().replace('.', '-')}${space()}=${space()}${value()}`, () => `{...${expr()}}`,
    ])()}`;
    const open = chance(0.2) ? '' : `${word()}${many(2, attribute, space())}`;
    if (open && chance(0.3)) return `<${open}${space()}/>`;
    const child = () => pick([holder, element, () => '{}', () => '{/* } */}', () => pick(['text', ' ', "\n it's // \\ &lt; \n", '"', 'π😀', ...(wild ? ['>', '}'] : [])])])();
    const close = wild && chance(0.1) ? word() : /^[^\s{]*/.exec(open)[0];
    return `<${open}${open ? space() : ''}>${many(3, child)}<${space()}/${space()}${close}${space()}>`;
  }

  function expr() {
    if (--budget < 0) return chance(0.5) ? name() : literal();
    return gap() + pick([
      name, name, literal, chain, ...(jsx ? [element, element, element] : []),
      () => `${operand()} ${pick(BINARY)} ${operand()}`, () => `${operand()}${pick(BINARY)}${operand()}`,
      unary, () => `${target()}${wild ? gap() : ''}${pick(['++', '--'])}`,
      () => `(${expr()})`, () => `(${expr()}, ${expr()})`,
      () => `${operand()} ? ${expr()} : ${expr()}`,
      () => `${target()} ${pick(ASSIGN)} ${expr()}`, () => `(${binding()} = ${expr()})`, arrow,
      () => `${operand()}${pick(['.', '?.'])}${pick(wild ? ['a', 'if', '#p'] : ['a', 'if'])}`, () => `${operand()}${pick(['', '?.'])}[${expr()}]`,
      () => `${operand()}${pick(['', '', '?.'])}(${many(3, () => (chance(0.1) ? '...' : '') + expr(), ', ')})`,
      () => `[${many(3, () => (chance(0.1) ? '' : (chance(0.1) ? '...' : '') + expr()), ', ')}]`,
      () => `{${many(3, () => pick([
        () => name(), () => `${key()}: ${expr()}`, () => method(false), () => `...${expr()}`, ...(wild ? [() => `${name()} = ${expr()}`] : []),
      ])(), ', ')}}`,
      () => `\`a\${${expr()}}b${chance(0.3) ? `\${${expr()}}` : ''}\``, () => `${operand()}\`t\${${expr()}}\``,
      () => functionText(false),
      () => `class ${chance(0.4) ? name() : ''}${classTail()}`,
      () => `new ${operand()}(${expr()})`, () => `import(${expr()})`,
      ...(wild ? [() => pick(['new.target', 'import.meta', 'super.a', 'super(a)']), () => `#p in ${expr()}`] : []),
    ])();
  }

  function declaration() {
    return `${pick(['var', 'let', 'const', 'let', ...(wild ? ['using', 'await using'] : [])])} ${many(1, () => `${binding()} = ${expr()}, `, '')}${binding()}${!wild || chance(0.8) ? ` = ${expr()}` : ''}`;
  }

  const loopBody = () => within({ loop: true }, statement);

  function moduleItem() {
    const text = () => (chance(0.7) ? '"m"' : pick(['"\\x6d"', "'\\\nm'", '"\\0"', ...(wild ? ['"\\01"', "'\\8'", '"\\ud800"'] : [])]));
    const attribute = () => `${pick(['type', '"type"', '"\\x74ype"', 'a', text()])}: ${text()}`;
    const source = () => `${text()}${chance(0.2) ? ` with {${wild ? many(3, attribute, ', ') : ' "\\x74ype": "json" '}}` : ''}`;
    const from = () => `from ${source()}`;
    const names = () => `{${many(3, () => pick([name(), `${name()} as ${name()}`, `default as ${name()}`, `${name()} as default`, `${text()} as ${name()}`, `${name()} as ${text()}`]), ', ')}}`;
    return pick([
      () => `import ${bound()} ${from()}`, () => `import {${many(2, () => `default as ${bound()}`, ', ')}} ${from()}`, () => `import * as ${bound()} ${from()}`,
      () => `import ${bound()}, {${many(2, () => `if as ${bound()}`, ', ')}} ${from()}`, () => `import ${source()}`, () => `export * ${from()}`,
      () => `export * as ${bound()} ${from()}`, () => `export {${many(2, () => `if as ${bound()}`, ', ')}} ${from()}`, ...(wild ? [() => `export ${names()}`] : []),
      () => `export default ${expr()}`, () => `export ${declaration()}`, () => `export default ${chance(0.3) ? 'async ' : ''}function ${params()} ${block()}`,
    ])() + end();
  }

  function statement(top = false) {
    if (--budget < 0) return `${name()}${end()}`;
    return gap() + pick([
      () => expr() + end(), () => expr() + end(), () => expr() + end(), () => declaration() + end(), () => declaration() + end(), block,
      () => `if (${expr()}) ${statement()}${chance(0.5) ? `else ${statement()}` : ''}`,
      () => `for (${pick([declaration, expr, () => ''])()}; ${expr()}; ${expr()}) ${loopBody()}`,
      () => `for ${scope.async && chance(0.1) ? 'await ' : ''}(${chance(0.6) ? `${pick(['var', 'let', 'const'])} ${binding()}` : target().trimStart()} ${pick(['in', 'of'])} ${expr()}) ${loopBody()}`,
      () => `while (${expr()}) ${loopBody()}`, () => `do ${loopBody()} while (${expr()})${end()}`,
      () => `${name()}: ${statement()}`,
      ...(wild || scope.loop ? [() => `${pick(['break', 'continue'])}${wild && chance(0.3) ? ` ${name()}` : ''}${end()}`] : []),
      ...(wild || scope.function ? [() => `return${chance(0.6) ? ` ${expr()}` : ''}${end()}`] : []), () => `throw ${wild ? expr() : operand().trimStart()}${end()}`,
      () => `switch (${expr()}) {${many(3, () => `${chance(0.8) ? `case ${expr()}` : 'default'}: ${many(2, statement, '')}`, '\n')}}`,
      () => `try ${block()} ${pick(['catch', `catch (${binding()})`])} ${block()}${chance(0.3) ? ` finally ${block()}` : ''}`,
      () => `${functionText(true)}\n`,
      () => `class ${bound()}${classTail()}\n`, () => `debugger${end()}`, () => ';', ...(wild || !module ? [() => `with (${expr()}) ${statement()}`] : []),
      ...(wild ? [() => `"use strict"${end()}`] : []), ...(module && (top === true || (wild && chance(0.1))) ? [moduleItem, moduleItem] : []),
    ])();
  }

  // One awkward construct in a short program, so that nothing else hides how it is judged.
  function focused() {
    const list = () => `(${chance(0.3) ? 'a, ' : ''}${pick(['b', '{ b }', '[b]'])} = ${tricky()})`;
    const body = () => pick(['{}', '{ super() }', '{ super.a }', '{ "use strict" }']);
    const member = () => `${pick(['', '', 'static ', 'get ', 'set ', 'async ', '*', 'static async '])}${key()}${pick(['()', '()', '(a)', ''])}`;
    return pick([
      () => `${pick(['', 'async '])}function${pick(['', '*'])} f${list()} {}`, () => `(${pick(['', 'async '])}${list()} => 1)`,
      () => `${pick(['', 'async '])}${list()}`, () => `({ ${pick(['', 'async ', '*', 'async *'])}a${list()} {} })`,
      () => `class A${pick(['', ' extends B'])} { ${many(2, () => { const m = member(); return m.endsWith(')') ? `${m} ${body()}` : `${m}${pick([' = 1', ''])};`; }, ' ')} }`,
      () => `({ ${many(3, () => `${key()}${pick([': a', ': a', '() {}'])}`, ', ')} }${pick(['', ' = b'])})`,
      ...(module ? [moduleItem, moduleItem] : []),
    ])();
  }

  if (seed % 4 === 3) {
    budget = 12;
    return focused();
  }
  return Array.from({ length: 1 + count(2) }, () => statement(true)).join('');
}

const TOKEN = /\s+|\/\*[^]*?\*\/|[\p{ID_Continue}$\\{}#]+?(?![\p{ID_Continue}$])|"[^"\n]*"|=>|\?\.|\.\.\.|[^\s]/gu;

// Deletes, repeats, swaps or replaces a few tokens.
export function mutate(src, seed) {
  const { pick, count } = random(seed);
  const tokens = src.match(TOKEN) ?? [];
  const extra = ['(', ')', '{', '}', '[', ']', '/', '`', '=>', '=', ',', ';', '\n', '.', '?.', '...', ':', '?', '*', 'async', 'await', 'let', 'in', 'of', '#p', '++', '<!--', '\\'];
  for (let i = 0; i <= count(2); i++) {
    const at = count(Math.max(tokens.length - 1, 0));
    pick([
      () => tokens.splice(at, 1), () => tokens.splice(at, 0, tokens[at] ?? ''), () => tokens.splice(at, 0, pick(extra)),
      () => tokens.splice(at, 1, pick(extra)), () => tokens.splice(at, 2, tokens[at + 1] ?? '', tokens[at] ?? ''),
    ])();
  }
  return tokens.join('');
}
