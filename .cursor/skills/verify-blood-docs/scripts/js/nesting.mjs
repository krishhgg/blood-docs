// Nests every construct of the grammar inside every construct that can hold it, thousands deep, on
// the main thread and on worker tasks. Each input must give `BD_JS_LIMIT`, never a crash. Chains
// such as `a=a=a=` or `A|A|A|` do not nest, so the depth limit does not count them.
// Usage: node nesting.mjs <driver> [mode]        mode `mx` adds JSX, `tm` TypeScript, `tmx` both
import { spawnSync } from 'node:child_process';

const [binary, mode = 'm'] = process.argv.slice(2);
const jsx = mode.includes('x');
const ts = mode.includes('t');
const DEEP = 3000;
// Steps by the place they stand in. Each leaves off at the place named after `→`. `@` is a number
// that no other step uses.
const atom = `${ts ? `
  a<→type a<A,→type a<A>(→assign a!(→assign a![→assign a<A>\`\${→assign new a<→type new a<A>(→assign function<A →bound function a<A=→type
  function(a:→type function(a?:→type function({a}:→type function(...a:→type function(this:→type function():→type function(a):a is →type
  function(a):asserts a is →type {a<A →bound {a(a:→type {a():→type {get a():→type {set a(a:→type {async*a():→type ` : ''}
  (→assign [→assign [, →assign [...→assign {a:→assign {[→assign {...→assign {a(){→list {get a(){→list {*[→assign
  {async *a(→params {set a(→params {"a"(→params {a=→assign function(){→list function(→params function*(){yield →assign
  function(){return →assign class{→member class{[→assign class extends →callee \`\${→assign a\`\${→assign
  a(→assign a[→assign a.b(a,→assign new a(→assign new →made`;
const callee = `${atom} a?.(→assign a?.[→assign import(→assign import.defer(→assign`;
const unary = `${callee} - →unary !→unary typeof →unary ++a[→assign${jsx ? ' <a>→child <>→child <a b={→assign <a b=<c d={→assign <a {...→assign' : ''}`;
const simple = `
  {→list a=→assign if(→assign if(a) →body if(a);else →body for(a=→assign for(;;) →body for(;→assign for(;;→assign for(a in →assign
  for(a of →assign for(let a of →assign for(const[a=→assign for(var{a:→binding while(→assign while(a) →body do →body do;while(→assign
  switch(→assign switch(a){case →assign switch(a){default:→list try{→list try{}catch{→list try{}catch({a=→assign try{}catch([→binding
  try{}finally{→list throw →assign a@:→body var a=→assign var[→binding`;
// A union takes no bare function type.
const operand = `A|→operand A&→operand keyof →operand A<→type A.b<A,→type A[→type (→type [→tuple {→members typeof a<→type \`\${→type \`a\${A}\${→type
  import("a").b<→type typeof import("a").b<→type A[][→type`;
const type = `${operand} |A|→operand &A&→operand (a:→type (a?:→type (...a:→type ({a}:→type ()=>→type new(a:→type new()=>→type <A →bound <A=→type <A>()=>→type A extends →operand A extends A?→type
  A extends A?A:→type A extends infer A extends →operand`;
const signatures = `a:→type a?:→type readonly a:→type [a:string]:→type a(a:→type a():→type [a:→type
  a<A →bound (a:→type ():→type new(a:→type new():→type get a():→type set a(a:→type a:A,b:→type a?():→type`;
const PLACES = {
  made: atom, callee, unary,
  assign: `${unary} a+→unary a< →unary a&&→unary a=>→body_of_arrow a=>{→list async a=>→body_of_arrow async()=>await →unary async()=>{→list (a=→assign async(a=→assign
    ({a=→assign a?→assign a?b:→assign a=→assign a||=→assign [a]=→assign {a}=→assign a**→unary a??→unary a||→unary
    ${ts ? `a?(→assign a?a=→assign a?(a=→assign a as →type a as A as →type a satisfies →type (a:→type (a?:→type ({a}:→type (a=1,b:→type ():→type (a):a is →type (...a:→type async(a:→type async():→type
    <A,B →bound <A,>(a:→type async<A,B=→type` : ''}`,
  body: simple,
  list: `${simple} a in →unary let{a=→assign let[→binding let{[→assign let a=→assign const{a:→binding {using a=→assign function a(→params function a(){→list
    function*a(){yield*→assign async function a(){await →unary async function a(){for await(a of →assign class A{→member class A extends →callee
    ${ts ? 'type A=→type type A<B →bound interface A{→signatures interface A<B →bound interface A extends B<→type let a:→type const{a}:→type try{}catch(a:→type function a<A →bound function a(a:→type function a():→type' : ''}`,
  member: `a(){→list a(→params get[→assign set a(→params async*a(){yield →assign [→assign a=→assign static{→list static a=→assign static async a(→params
    #a@=→assign #a@(){→list constructor(){→list${ts ? ' a<A →bound a<A>(a:→type static a<A>():→type' : ''}`,
  child: !jsx ? '' : 'a {→assign <a>→child <b/><></>{"c"}<a>→child <a.b c={→assign <a b=<>→child',
  // A method is no pattern, but the parser only finds out after reading it.
  params: 'a=→assign {a=→assign {a:→binding [→binding ...[→binding {[→assign {a(→params',
  ...ts && {
    operand, type, signatures,
    bound: 'extends →type extends A=→type ,A →bound',
    tuple: `${type} a:→type a?:→type ...→type ...a:→type A,→tuple`,
    // An interface has no mapped types.
    members: `${signatures} [a in →type [a in A]:→type [a in A as →type -readonly[a in A]-?:→type`,
  },
  binding: '{a=→assign {a:→binding [→binding [,→binding [...→binding {...→binding {[→assign {a(→params',
};

const steps = Object.entries(PLACES).flatMap(([from, text]) => [...text.matchAll(/(\S.*?)→(\w+)(?=\s|$)/g)].map(([, open, to]) => ({ from, open, to })));
// `=> {` begins a block.
for (const s of steps.filter(s => s.from === 'assign' && !s.open.startsWith('{'))) steps.push({ ...s, from: 'body_of_arrow' });
const after = Object.groupBy(steps, s => s.from);
for (const { open, to } of steps) if (!after[to]) throw new Error(`no steps after ${open}`);

// The shortest way from one place to another. A type leads nowhere but to other types.
function way(from, to) {
  const queue = [[from, []]];
  const seen = new Set();
  for (const [place, path] of queue) {
    if (place === to && path.length > 0) return path;
    if (seen.has(place)) continue;
    seen.add(place);
    for (const s of after[place]) queue.push([s.to, [...path, s]]);
  }
}

function write(path) {
  let n = 0;
  const [first] = path;
  const start = { list: '', body: '', member: 'class A{', params: 'function a(', binding: 'let[', child: 'a=<a>', type: 'a as ', operand: 'a as A|', tuple: 'a as [', members: 'a as {', signatures: 'interface A{', bound: 'a=<A,B ' }[first.from] ?? 'a=';
  return close(start + path.map(s => s.open.replaceAll('@', () => n++)).join(''));
}

const END = { '${': '}', '`': '`', '<': '>', '(': ')', '[': ']', '{': '}' };
// Ends every bracket, so that only the depth is wrong. A `<` that nothing ends gets another error.
function close(src) {
  const ends = [];
  for (const [t] of src.matchAll(/=>|\$\{|[`<>()[\]{}]/g)) {
    if (t === ends.at(-1)) ends.pop();
    else if (END[t]) ends.push(END[t]);
  }
  return `${src} ${ends.reverse().join('')}`;
}

const CHAIN = new Set(['a=', 'a||=', '[a]=', '{a}=', 'a?b:', 'if(a);else ', 'A|', 'A&', ',A ', 'A,']);
// What the parser reads as types first, and as something else when no `>`, `=>` or `?` follows. The
// end is missing here, so any answer will do. The same goes for type arguments after `extends`.
const GUESS = new Set(['a<', 'a<A,', 'new a<', '<A,B ', '<A,>(a:', 'async<A,B=', '(a):a is ', 'A extends infer A extends ']);
const isGuess = path => path.some(s => GUESS.has(s.open)) || (path.some(s => /^class.* extends $/.test(s.open)) && path.some(s => s.open.includes('a<A>')));
// `A|keyof A|` is flat, but `keyof keyof` is not.
const isChain = cycle => cycle.every((s, i) => CHAIN.has(s.open) || (s.open === 'keyof ' && cycle[(i + 1) % cycle.length].open !== 'keyof '));
const answerTo = (path, cycle = path) => (isGuess(path) ? /^(!BD_JS_|\d+$)/ : isChain(cycle) ? /^(!BD_JS_SYNTAX|\d+$)/ : /^!BD_JS_LIMIT/);

const inputs = [];
for (const a of steps) {
  for (const b of after[a.to]) {
    const back = b.to === a.from ? [] : way(b.to, a.from);
    // Types never lead back to an expression, so there the rest repeats something inside a type.
    const self = way(b.to, b.to);
    const lead = back ? [] : [a, b, ...(self ? [] : way(b.to, 'type'))];
    const cycle = back ? [a, b, ...back] : self ?? way('type', 'type');
    const path = [...lead, ...Array(Math.ceil(DEEP / cycle.length)).fill(cycle).flat()];
    inputs.push({ name: `${a.open} ${b.open}`, expected: answerTo(path, cycle), src: write(path) });
  }
}
const pairs = inputs.length;
let state = 1;
const next = n => { state = (state * 48271) % 2147483647; return state % n; };
for (let i = 0; i < 2000; i++) {
  const path = [];
  let place = 'list';
  const types = next(600);
  while (path.length < DEEP) {
    const step = after[place][next(after[place].length)];
    if (path.length < types && !way(step.to, 'list')) continue;
    if (i % 2 && GUESS.has(step.open)) continue;
    path.push(step);
    place = step.to;
  }
  inputs.push({ name: `random ${i}`, expected: answerTo(path), src: write(path) });
}

function answers(batch) {
  const input = batch.map(({ src }) => `${mode} ${Buffer.byteLength(src)}\n${src}\n`).join('');
  const r = spawnSync(binary, ['quiet', 'pool'], { input, maxBuffer: 2 ** 28 });
  if (r.status === 0) return r.stdout.toString().split('\n').slice(0, batch.length);
  if (batch.length === 1) return [`crashed with ${r.status ?? r.signal}`];
  const half = batch.length >> 1;
  return [...answers(batch.slice(0, half)), ...answers(batch.slice(half))];
}

const wrong = {};
for (let i = 0; i < inputs.length; i += 200) {
  const batch = inputs.slice(i, i + 200);
  answers(batch).forEach((answer, k) => {
    if (!batch[k].expected.test(answer)) (wrong[answer.replace(/\d+:\d+/, '')] ??= []).push(`${batch[k].name}: ${answer} ${batch[k].src.slice(0, 100)}`);
  });
}
for (const [kind, list] of Object.entries(wrong)) console.log(`FAIL ${list.length} times ${kind}\n  ${list.slice(0, 3).join('\n  ')}`);
console.log(`${steps.length} constructs, ${pairs} pairs and ${inputs.length - pairs} random mixes, each ${DEEP} deep: ${Object.values(wrong).flat().length} wrong`);
if (Object.keys(wrong).length) process.exitCode = 1;
