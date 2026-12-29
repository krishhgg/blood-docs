// Converts an Acorn tree to the node shape bdocs.js produces:
// [kind, op, flags, start, end, children]. `null` ranges are ones Acorn does not record.
const F = {
  async: 1, generator: 2, static: 4, get: 8, set: 16, optional: 32, chain: 64, shorthand: 128,
  prefix: 256, delegate: 512, await: 1024, noSemicolon: 2048, trailingComma: 4096,
};
const OPS = {
  '<': 'Lt', '>': 'Gt', '<=': 'LtEq', '>=': 'GtEq', '==': 'EqEq', '!=': 'NotEq', '===': 'EqEqEq', '!==': 'NotEqEq',
  '+': 'Plus', '-': 'Minus', '*': 'Star', '**': 'StarStar', '/': 'Slash', '%': 'Percent', '++': 'PlusPlus',
  '--': 'MinusMinus', '<<': 'Shl', '>>': 'Shr', '>>>': 'UShr', '&': 'Amp', '|': 'Pipe', '^': 'Caret', '!': 'Bang',
  '~': 'Tilde', '&&': 'AmpAmp', '||': 'PipePipe', '??': 'QuestionQuestion', in: 'In', instanceof: 'Instanceof',
  typeof: 'Typeof', void: 'Void', delete: 'Delete', var: 'Var', let: 'Let', const: 'Const', using: 'Using',
  'await using': 'AwaitUsing', '=': 'Eq',
};
const operator = op => OPS[op] ?? `${OPS[op.slice(0, -1)]}Eq`;

export function shape(program, src) {
  const make = (n, kind, children = [], flags = 0, op = 'None') => [kind, op, flags, n.start, n.end, children];
  const absent = ['Absent', 'None', 0, null, null, []];
  const at = n => (n ? go(n) : absent);
  const statement = (n, kind, children) => make(n, kind, children, src[n.end - 1] === ';' ? 0 : F.noSemicolon);
  const key = n => (n.computed ? ['Computed', 'None', 0, null, null, [go(n.key)]] : go(n.key));
  const accessor = n => (n.kind === 'get' ? F.get : n.kind === 'set' ? F.set : 0);
  const functionFlags = f => (f.async ? F.async : 0) | (f.generator ? F.generator : 0);
  const callable = (n, kind) => {
    const params = ['Params', 'None', 0, null, null, n.params.map(go)];
    return make(n, kind, [at(n.id), params, go(n.body)], functionFlags(n));
  };
  const method = (n, extra) => make(n, 'Method', [key(n), go(n.value)], extra | accessor(n) | functionFlags(n.value));
  const attributes = n => (n.attributes?.length ? [['Attributes', 'None', 0, null, null, n.attributes.map(go)]] : []);
  const variables = (n, end) => {
    const flags = end && src[n.end - 1] !== ';' ? F.noSemicolon : 0;
    return make(n, 'VariableDeclaration', n.declarations.map(go), flags, operator(n.kind));
  };
  const loopHead = n => (n?.type === 'VariableDeclaration' ? variables(n, false) : at(n));

  // Links from the first `?.` outward belong to the chain.
  function link(n) {
    const inner = n.type === 'CallExpression' ? n.callee : n.object;
    const isLink = inner.type === 'CallExpression' || inner.type === 'MemberExpression';
    const [base, chained] = isLink ? link(inner) : [go(inner), false];
    const flags = n.optional ? F.optional | F.chain : chained ? F.chain : 0;
    if (n.type === 'CallExpression') return [make(n, 'Call', [base, ...n.arguments.map(go)], flags), flags !== 0];
    return [make(n, n.computed ? 'Index' : 'Member', [base, go(n.property)], flags), flags !== 0];
  }

  function jsx(n) {
    const plain = (kind, children) => [kind, 'None', 0, null, null, children];
    switch (n.type) {
      case 'JSXElement': {
        const open = n.openingElement;
        const attributes = plain('JsxAttributes', open.attributes.map(go));
        if (open.selfClosing) return make(n, 'JsxElement', [go(open.name), attributes, absent]);
        return make(n, 'JsxElement', [go(open.name), attributes, plain('JsxChildren', n.children.map(go)), go(n.closingElement.name)]);
      }
      case 'JSXFragment': return make(n, 'JsxFragment', [plain('JsxChildren', n.children.map(go))]);
      case 'JSXAttribute': return make(n, 'JsxAttribute', [go(n.name), at(n.value)]);
      case 'JSXSpreadAttribute': return make(n, 'JsxSpread', [go(n.argument)]);
      case 'JSXExpressionContainer': return make(n, 'JsxExpression', [n.expression.type === 'JSXEmptyExpression' ? absent : go(n.expression)]);
      case 'JSXText': return make(n, 'JsxText');
      case 'JSXIdentifier': return make(n, 'JsxName');
      case 'JSXNamespacedName': return make(n, 'JsxNamespacedName', [go(n.namespace), go(n.name)]);
      case 'JSXMemberExpression': return make(n, 'JsxMember', [go(n.object), go(n.property)]);
      default: throw new Error(`no shape for ${n.type}`);
    }
  }

  function literal(n) {
    if (n.regex) return make(n, 'Regex');
    if (n.bigint !== undefined) return make(n, 'BigInt');
    if (n.value === null) return make(n, 'Null');
    if (typeof n.value === 'boolean') return make(n, n.value ? 'True' : 'False');
    return make(n, typeof n.value === 'string' ? 'String' : 'Number');
  }

  function go(n) {
    if (!n) return absent;
    if (n.type.startsWith('JSX')) return jsx(n);
    switch (n.type) {
      case 'Program': return make(n, 'Program', n.body.map(go));
      case 'BlockStatement': return make(n, 'Block', n.body.map(go));
      case 'EmptyStatement': return make(n, 'EmptyStatement');
      case 'ExpressionStatement':
        return statement(n, n.directive !== undefined ? 'Directive' : 'ExpressionStatement', [go(n.expression)]);
      case 'VariableDeclaration': return variables(n, true);
      case 'VariableDeclarator': return make(n, 'Declarator', [go(n.id), at(n.init)]);
      case 'IfStatement': return make(n, 'If', [go(n.test), go(n.consequent), at(n.alternate)]);
      case 'ForStatement': return make(n, 'For', [loopHead(n.init), at(n.test), at(n.update), go(n.body)]);
      case 'ForInStatement': return make(n, 'ForIn', [loopHead(n.left), go(n.right), go(n.body)]);
      case 'ForOfStatement':
        return make(n, 'ForOf', [loopHead(n.left), go(n.right), go(n.body)], n.await ? F.await : 0);
      case 'WhileStatement': return make(n, 'While', [go(n.test), go(n.body)]);
      case 'DoWhileStatement': return statement(n, 'DoWhile', [go(n.body), go(n.test)]);
      case 'WithStatement': return make(n, 'With', [go(n.object), go(n.body)]);
      case 'ReturnStatement': return statement(n, 'Return', [at(n.argument)]);
      case 'ThrowStatement': return statement(n, 'Throw', [go(n.argument)]);
      case 'BreakStatement': return statement(n, 'Break', [at(n.label)]);
      case 'ContinueStatement': return statement(n, 'Continue', [at(n.label)]);
      case 'DebuggerStatement': return statement(n, 'Debugger', []);
      case 'TryStatement': return make(n, 'Try', [go(n.block), at(n.handler), at(n.finalizer)]);
      case 'CatchClause': return make(n, 'CatchClause', [at(n.param), go(n.body)]);
      case 'SwitchStatement': return make(n, 'Switch', [go(n.discriminant), ...n.cases.map(go)]);
      case 'SwitchCase': return make(n, 'Case', [at(n.test), ...n.consequent.map(go)]);
      case 'LabeledStatement': return make(n, 'Labeled', [go(n.label), go(n.body)]);

      case 'ImportDeclaration':
        return statement(n, 'ImportDeclaration', [...n.specifiers.map(go), go(n.source), ...attributes(n)]);
      case 'ImportDefaultSpecifier': return make(n, 'ImportDefault', [go(n.local)]);
      case 'ImportNamespaceSpecifier': return make(n, 'ImportNamespace', [go(n.local)]);
      case 'ImportSpecifier':
        return n.imported.start === n.local.start ? make(n, 'ImportSpecifier', [go(n.local)], F.shorthand)
          : make(n, 'ImportSpecifier', [go(n.imported), go(n.local)]);
      case 'ExportSpecifier':
        return n.local.start === n.exported.start ? make(n, 'ExportSpecifier', [go(n.local)], F.shorthand)
          : make(n, 'ExportSpecifier', [go(n.local), go(n.exported)]);
      case 'ExportNamedDeclaration':
        if (n.declaration) return make(n, 'ExportDeclaration', [go(n.declaration)]);
        return statement(n, 'ExportNamed', [...n.specifiers.map(go), ...(n.source ? [go(n.source)] : []), ...attributes(n)]);
      case 'ExportAllDeclaration': return statement(n, 'ExportAll', [at(n.exported), go(n.source), ...attributes(n)]);
      case 'ExportDefaultDeclaration':
        return /^(Function|Class)Declaration$/.test(n.declaration.type) ? make(n, 'ExportDefault', [go(n.declaration)])
          : statement(n, 'ExportDefault', [go(n.declaration)]);
      case 'ImportAttribute': return make(n, 'Attribute', [go(n.key), go(n.value)]);

      case 'Identifier': return make(n, 'Ident');
      case 'PrivateIdentifier': return make(n, 'PrivateName');
      case 'Literal': return literal(n);
      case 'ThisExpression': return make(n, 'This');
      case 'Super': return make(n, 'Super');
      case 'MetaProperty': return make(n, n.meta.name === 'new' ? 'NewTarget' : 'ImportMeta');
      case 'TemplateElement': return make(n, 'TemplateChunk');
      case 'TemplateLiteral':
        return make(n, 'Template', n.quasis.flatMap((q, i) => (i ? [go(n.expressions[i - 1]), go(q)] : [go(q)])));
      case 'TaggedTemplateExpression': return make(n, 'TaggedTemplate', [go(n.tag), go(n.quasi)]);
      case 'ArrayExpression': return make(n, 'Array', n.elements.map(at));
      case 'ArrayPattern': return make(n, 'ArrayPattern', n.elements.map(at));
      case 'ObjectExpression': return make(n, 'Object', n.properties.map(go));
      case 'ObjectPattern': return make(n, 'ObjectPattern', n.properties.map(go));
      case 'Property':
        if (n.method || n.kind !== 'init') return method(n, 0);
        return n.shorthand ? make(n, 'Property', [go(n.value)], F.shorthand) : make(n, 'Property', [key(n), go(n.value)]);
      case 'SpreadElement': return make(n, 'Spread', [go(n.argument)]);
      case 'RestElement': return make(n, 'Rest', [go(n.argument)]);
      case 'AssignmentPattern': return make(n, 'AssignPattern', [go(n.left), go(n.right)]);
      case 'SequenceExpression': return make(n, 'Sequence', n.expressions.map(go));
      case 'ParenthesizedExpression': return make(n, 'Paren', [go(n.expression)]);
      case 'YieldExpression': return make(n, 'Yield', [at(n.argument)], n.delegate ? F.delegate : 0);
      case 'AwaitExpression': return make(n, 'Await', [go(n.argument)]);
      case 'FunctionDeclaration':
      case 'FunctionExpression': return callable(n, 'Function');
      case 'ArrowFunctionExpression': return callable(n, 'Arrow');
      case 'ClassDeclaration':
      case 'ClassExpression': return make(n, 'Class', [at(n.id), at(n.superClass), go(n.body)]);
      case 'ClassBody': return make(n, 'ClassBody', n.body.map(go));
      case 'MethodDefinition': return method(n, n.static ? F.static : 0);
      case 'PropertyDefinition': {
        const flags = (n.static ? F.static : 0) | (src[n.end - 1] === ';' ? 0 : F.noSemicolon);
        return make(n, 'Field', [key(n), at(n.value)], flags);
      }
      case 'StaticBlock': return make(n, 'StaticBlock', n.body.map(go), F.static);
      case 'UnaryExpression': return make(n, 'Unary', [go(n.argument)], 0, operator(n.operator));
      case 'UpdateExpression': return make(n, 'Update', [go(n.argument)], n.prefix ? F.prefix : 0, operator(n.operator));
      case 'BinaryExpression': return make(n, 'Binary', [go(n.left), go(n.right)], 0, operator(n.operator));
      case 'LogicalExpression': return make(n, 'Logical', [go(n.left), go(n.right)], 0, operator(n.operator));
      case 'AssignmentExpression': return make(n, 'Assign', [go(n.left), go(n.right)], 0, operator(n.operator));
      case 'ConditionalExpression': return make(n, 'Conditional', [go(n.test), go(n.consequent), go(n.alternate)]);
      case 'NewExpression': return make(n, 'New', [go(n.callee), ...n.arguments.map(go)]);
      case 'ImportExpression': return make(n, 'ImportCall', [go(n.source), ...(n.options ? [go(n.options)] : [])]);
      case 'ChainExpression': return link(n.expression)[0];
      case 'CallExpression':
      case 'MemberExpression': return link(n)[0];
    }
    throw new Error(`no shape for ${n.type}`);
  }
  return go(program);
}

// Returns a description of the first difference, or null.
export function difference(ours, theirs, path = '') {
  const here = `${path}/${theirs[0]}`;
  const flags = ours[2] & ~F.trailingComma;
  if (ours[0] !== theirs[0] || ours[1] !== theirs[1] || flags !== theirs[2]) {
    return `${here}: got ${ours[0]} ${ours[1]} ${flags}, expected ${theirs[0]} ${theirs[1]} ${theirs[2]}`;
  }
  if (theirs[3] !== null && (ours[3] !== theirs[3] || ours[4] !== theirs[4])) {
    return `${here}: got ${ours[3]}..${ours[4]}, expected ${theirs[3]}..${theirs[4]}`;
  }
  // Acorn does not tell `with {}` apart from no attributes.
  let end = ours[3];
  for (const child of ours[5]) {
    if (child[3] < end || child[4] > ours[4]) return `${here}: ${child[0]} ${child[3]}..${child[4]} lies outside ${ours[3]}..${ours[4]} or its place`;
    end = child[4];
  }
  const children = ours[5].filter(c => !(c[0] === 'Attributes' && c[5].length === 0));
  if (children.length !== theirs[5].length) return `${here}: got ${children.length} children, expected ${theirs[5].length}`;
  for (let i = 0; i < children.length; i++) {
    const found = difference(children[i], theirs[5][i], here);
    if (found) return found;
  }
  return null;
}

// Damages one random node of `ours` in place, in a way that `difference` must notice.
export function damage(ours, theirs, rng) {
  const nodes = [];
  const visit = (node, reference) => {
    nodes.push([node, reference[3] !== null]);
    node[5].filter(c => !(c[0] === 'Attributes' && c[5].length === 0)).forEach((c, i) => visit(c, reference[5][i] ?? c));
  };
  visit(ours, theirs);
  const [node, hasRange] = nodes[Math.floor(rng() * nodes.length)];
  const damages = [
    ['kind', () => { node[0] += '?'; }],
    ['operator', () => { node[1] += '?'; }],
    ['flags', () => { node[2] ^= F.async; }],
    ['extra child', () => { node[5].push(['Absent', 'None', 0, 0, 0, []]); }],
    ...(hasRange ? [['start', () => { node[3]++; }], ['end', () => { node[4]--; }]] : []),
    ...(node[5].length > 1 && node[0] !== 'ImportDeclaration' && !node[0].startsWith('Export')
      ? [['missing child', () => { node[5].pop(); }]] : []),
  ];
  const [what, apply] = damages[Math.floor(rng() * damages.length)];
  apply();
  return `${what} of ${node[0]}`;
}
