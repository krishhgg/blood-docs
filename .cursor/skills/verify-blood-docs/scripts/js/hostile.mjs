// Feeds bdocs.js deeply nested and very long input. Every case must finish, and doubling a long
// input must not take much more than twice the time and memory.
// Usage: node hostile.mjs <driver>        needs GNU time at /usr/bin/time
import { spawnSync } from 'node:child_process';

const binary = process.argv[2];
const NESTED = {
  paren: ['(', '1', ')'], array: ['[', '', ']'], object: ['({a:', '1', '})'], pattern: ['[', 'a', '] = 1'],
  arrow: ['a => ', '1', ''], asyncArrow: ['async (a) => ', '1', ''], arrowDefault: ['(a = ', '1', ') => 1'],
  functionBody: ['(function () {', '', '})'], method: ['({ m() {', '', '} })'], block: ['{', '', '}'],
  unary: ['- ', '1', ''], typeof: ['typeof ', '1', ''], update: ['++a[', '0', ']'], power: ['a ** ', '1', ''],
  assign: ['[a = ', '1', ']'], conditional: ['[a ? b : ', '1', ']'], consequent: ['a ? ', '1', ' : b'],
  call: ['f(', '', ')'], asyncCall: ['async(', '', ')'], index: ['a[', '0', ']'], template: ['`${', '1', '}`'],
  new: ['new ', 'A', ''], await: ['await ', '1', ''], class: ['(class { x = ', '1', '})'],
  heritage: ['(class extends ', 'A', ' {})'], heritageOnly: ['(class extends ', '', ''], staticBlock: ['class A { static {', '', '} }'],
  if: ['if (a) ', ';', ''], else: ['if (a) ; else {', '', '}'], for: ['for (;;) ', ';', ''], while: ['while (a) ', ';', ''],
  do: ['do ', ';', ' while (a)'], label: ['', '', ''], switch: ['switch (a) { default: ', '', '}'],
  try: ['try {', '', '} finally {}'], spread: ['[...', 'a', ']'], computed: ['({[', 'a', ']: 1})'], opens: ['([{a:', '', ''],
  jsx: ['<a>', '', '</a>'], jsxFragment: ['<>', '', '</>'], jsxAttribute: ['<a b={', '1', '}/>'], jsxChild: ['<a>{', '1', '}</a>'],
  jsxValue: ['<a b=', '<c/>', '/>'], jsxOpens: ['<a b={(', '', ''],
  tsParenType: ['(', 'b', ')'], tsTypeArgs: ['b<', 'c', '>'], tsObjectType: ['{ a: ', 'b', ' }'],
  tsFunctionType: ['(a: ', 'b', ') => c'], tsReturnType: ['(a) => ', 'b', ''], tsConditional: ['a extends b ? c : ', 'd', ''],
  tsInfer: ['a extends (infer B extends ', 'c', ') ? d : e'], tsTuple: ['[a: ', 'b', ']'], tsPatternType: ['({ a }: ', 'b', ') => c'],
  tsKeyof: ['keyof ', 'a', ''], tsTemplate: ['`${', 'a', '}`'], tsGuess: ['a ? (b) : ', 'c', ' => d'], tsArrows: ['a ? (b): c => ', 'd', ' : e'],
  tsGeneric: ['<T>(a = ', '1', ') => b'], tsAssertion: ['<A>', 'b', ''], tsCalls: ['f<A>(', '1', ')'], tsAs: ['(', 'a', ' as B)'],
  tsAsync: ['async <T>(a = ', '1', ') => b'], tsOpens: ['a ? (', '', ''], tsParams: ['(a: ', '', ''],
};
const LONG = {
  elseIf: n => 'if(a);else '.repeat(n) + ';', conditionals: n => 'a ? b : '.repeat(n) + '1', assignments: n => 'a = '.repeat(n) + '1',
  statements: n => 'a = b + 1;\n'.repeat(n), binary: n => 'a + '.repeat(n) + '1', members: n => 'a' + '.b'.repeat(n * 2),
  calls: n => 'a' + '(1)'.repeat(n), optional: n => 'a' + '?.b'.repeat(n), sequence: n => 'a, '.repeat(n) + 'a',
  array: n => `[${'1,'.repeat(n)}]`, params: n => `(${Array.from({ length: n }, (_, i) => `a${i}`)}) => 1`,
  sameParams: n => `function f(${'a, '.repeat(n)}a) { "use strict" }`, holes: n => `[${','.repeat(n * 4)}] = a`,
  labels: n => Array.from({ length: n }, (_, i) => `a${i}:`).join(' ') + ';', comments: n => '/* a */ '.repeat(n),
  openComments: n => '/*'.repeat(n * 2), lines: n => '\n'.repeat(n * 4), regexes: n => 'a = /[/]b/g;'.repeat(n),
  strings: n => `"${'\\n'.repeat(n)}"`, template: n => '`' + '${a}'.repeat(n) + '`', divisions: n => 'a / '.repeat(n) + 'a',
  names: n => 'ab'.repeat(n * 2), escapes: n => '\\u0061'.repeat(n), privateNames: n =>
    'class A { static x = '.repeat(100) + `class { ${Array.from({ length: n }, (_, i) => `#a${i};`).join('')} x = this.#b }` + '}'.repeat(100),
  privateUses: n => `class Z { #a; x = ${'class { x = '.repeat(100)}[${'this.#a,'.repeat(n)}]${'}'.repeat(100)} }`,
  attributes: n => `import "a" with { ${Array.from({ length: n }, (_, i) => `a${i}: "b"`)} }`,
  slashes: n => 'a\n' + '/a'.repeat(n), parens: n => '() '.repeat(n), async: n => 'async '.repeat(n), lets: n => 'let\n'.repeat(n),
  jsxSiblings: n => `<>${'<a/>b'.repeat(n)}</>`, jsxText: n => `<a>${'b\n'.repeat(n * 2)}</a>`, jsxAttributes: n => `<a ${'b="c" '.repeat(n)}/>`,
  jsxMember: n => `<a${'.b'.repeat(n)}></a${'.b'.repeat(n)}>`, jsxUnclosed: n => `<a>${'<b/>{}'.repeat(n)}`,
  tsUnion: n => `type A = ${'| b '.repeat(n)}`, tsMembers: n => `interface A { ${'b: c; d(): e;'.repeat(n)} }`, tsArrays: n => `type A = b${'[]'.repeat(n)}`,
  tsCast: n => `a${' as b'.repeat(n)}`, tsNonNull: n => `a${'!'.repeat(n)}`, tsComparisons: n => 'a < b, '.repeat(n) + 'c', tsChevrons: n => 'a < '.repeat(n) + 'b',
  tsShifts: n => 'a << '.repeat(n) + 'b', tsQuestions: n => 'a ? (b) : '.repeat(n) + 'c', tsGenerics: n => 'a<b>(c);'.repeat(n), tsParens: n => '(a) ? (b) : c;'.repeat(n / 2),
  // Every `<` here could begin type arguments, and nothing is nested.
  tsFlatLines: n => ('a < b, '.repeat(400) + 'c;\n').repeat(n / 400), tsFlatCalls: n => ('f(' + 'a < b, '.repeat(40) + 'c);\n').repeat(n / 40),
  tsFlatArguments: n => `f(${'a < b, '.repeat(n)}c)`, tsFlatArray: n => `[${'a < b, '.repeat(n)}c]`, tsFlatObject: n => `({ ${'a: b < c, '.repeat(n)} })`,
  tsFlatLogic: n => 'a < b && '.repeat(n) + 'c', tsFlatBits: n => 'a < b | '.repeat(n) + 'c', tsFlatPairs: n => 'a < b > c, '.repeat(n) + 'd',
  tsFlatArrows: n => `f(${'a => b < c, '.repeat(n)}d)`, tsFlatBlocks: n => 'if (a < b) { c < d; }\n'.repeat(n / 2), tsFlatGroups: n => `f(${'(a < b), '.repeat(n)}c)`,
  tsFlatThenCall: n => `[${'a < b, '.repeat(n)}c<d>(e)]`, tsFlatConditions: n => `[${'a ? (b) : c => d, '.repeat(n / 2)}]`, tsFlatObjects: n => `[${'a ? (b) : { c: d, e: f }, '.repeat(n / 2)}]`,
  tsFlatCasts: n => `[${'<T>(a), '.repeat(n)}]`, tsFlatInfer: n => `type A = [${'B extends (infer C extends D) ? E : F, '.repeat(n / 4)}]`,
  tsFlatPatterns: n => `type A = [${'({ a }: B) => C, '.repeat(n / 2)}]`, tsFlatParens: n => `type A = [${'({ a: B }), '.repeat(n / 2)}]`,
  tsTypes: n => 'type A = b;'.repeat(n), tsArguments: n => `a<${'b, '.repeat(n)}`,
  exports: n => `export { ${'a as b, '.repeat(n)} } from "a"`, classMembers: n => `class A { ${'a(){}b;'.repeat(n)} }`,
};

// JSX and TypeScript cases need their grammar. Everything else runs without either.
const modeOf = name => (name.startsWith('jsx') ? 'mx' : name.startsWith('ts') ? 'tm' : 'm');

function parse(mode, src, extra = []) {
  const input = Buffer.from(`${mode} ${Buffer.byteLength(src)}\n${src}\n`);
  const start = process.hrtime.bigint();
  const r = spawnSync('/usr/bin/time', ['-f', '%M', binary, 'quiet', ...extra], { input, maxBuffer: 2 ** 28, timeout: 60_000 });
  const ms = Number(process.hrtime.bigint() - start) / 1e6;
  if (r.status !== 0) throw new Error(`driver died: ${r.status ?? r.signal}`);
  return { ms, mib: Number(r.stderr.toString().trim().split('\n').at(-1)) / 1024, answer: r.stdout.toString().trim().slice(0, 100) };
}

let failed = 0;
const fail = message => { failed++; console.log(`FAIL ${message}`); };

for (const [name, [open, middle, close]] of Object.entries(NESTED)) {
  const accepted = [];
  const before = /Type|Conditional|Infer|Tuple|Keyof|Template$/.test(name) && name.startsWith('ts') ? 'type A = ' : '';
  for (const depth of [10, 100, 250, 1000, 100_000]) {
    const parts = name === 'label' ? [Array.from({ length: depth }, (_, i) => `a${i}: `).join(''), ';', ''] : [open.repeat(depth), middle, close.repeat(depth)];
    const { answer } = parse(modeOf(name), before + parts.join(''), ['pool']);
    if (!answer.startsWith('!')) accepted.push(depth);
    if (depth === 100_000 && !answer.startsWith('!')) fail(`${name}: accepted ${depth} levels`);
    if (depth === 100_000 && !answer.startsWith('!BD_JS_LIMIT')) fail(`${name}: ${answer}`);
  }
  console.log(`nested ${name}: accepts ${accepted.join(', ')}`);
}
for (const [name, make] of Object.entries(LONG)) {
  const size = 160_000;
  const best = n => Math.min(...[0, 1, 2].map(() => parse(modeOf(name), make(n)).ms));
  const [one, two] = [best(size), best(size * 2)];
  const { answer, mib } = parse(modeOf(name), make(size));
  const twice = parse(modeOf(name), make(size * 2));
  // Only labels nest here.
  if (name !== 'labels' && twice.answer.startsWith('!BD_JS_LIMIT')) fail(`${name}: ${twice.answer}`);
  const ratio = two / one;
  console.log(`long ${name}: ${one.toFixed(0)} ms, ${two.toFixed(0)} ms, x${ratio.toFixed(2)}, ${twice.mib.toFixed(0)} MiB ${answer}`);
  if (ratio > 3 && two > 200) fail(`${name}: doubling the input took ${ratio.toFixed(2)} times as long`);
  if (!(twice.mib < 64 || twice.mib < 3 * mib)) fail(`${name}: doubling the input took ${mib.toFixed(0)} MiB to ${twice.mib.toFixed(0)} MiB`);
}
if (failed) process.exitCode = 1;
