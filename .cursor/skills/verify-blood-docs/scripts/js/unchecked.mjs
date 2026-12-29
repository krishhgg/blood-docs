// Early errors that bdocs.js documents as unchecked, by the Acorn message that reports them.
const UNCHECKED = [
  [/has already been declared/, 'repeated bindings'],
  [/^Invalid regular expression|^Invalid regular expression flag/, 'regular expression patterns'],
  [/^Duplicate export|^Export '.*' is not defined/, 'export names'],
];

export const uncheckedBy = message => UNCHECKED.find(([pattern]) => pattern.test(message ?? ''))?.[1];
