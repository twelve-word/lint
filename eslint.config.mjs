// The shared ESLint rules for every Twelveword project. Twelveword decided this on 2026-11-22.
// Errors: rules that catch real bugs, the one architecture rule, and GUIDANCE.md Code rules that a
// linter checks with no false positives. Warnings: GUIDANCE.md Code rules whose hits are often
// correct code. Style stays with each project's own config.
// The hook loads the project's own config from ESLINT_PROJECT_CONFIG and adds these rules on top.
const { default: projectConfig } = await import(process.env.ESLINT_PROJECT_CONFIG);

// GUIDANCE.md Code: a name says what the thing holds or does. ESLint's id-denylist also flags
// object keys and type fields, which another system often defines, so this rule checks only
// the names a file declares: variables, functions, parameters and catch bindings.
const BANNED_NAMES = new Set(["data", "info", "result", "handle", "process", "tmp", "x"]);
const bannedName = {
  meta: {
    type: "suggestion",
    messages: { banned: "`{{name}}` says nothing about what it holds or does. Name it for that." },
  },
  create(context) {
    const check = (node) => {
      if (node?.type === "Identifier" && BANNED_NAMES.has(node.name)) {
        context.report({ node, messageId: "banned", data: { name: node.name } });
      }
    };
    const checkFunction = (node) => {
      check(node.id);
      node.params.forEach(check);
    };
    return {
      VariableDeclarator: (node) => check(node.id),
      FunctionDeclaration: checkFunction,
      FunctionExpression: checkFunction,
      ArrowFunctionExpression: checkFunction,
      CatchClause: (node) => check(node.param),
    };
  },
};

export default [
  ...[projectConfig].flat(),
  // This repo's own fixture, which breaks every rule on purpose. check_rules.sh lints it with
  // --no-ignore; the edit hook and pre-commit skip it.
  { ignores: ["**/breaks_every_rule.ts"] },
  {
    rules: {
      "no-empty": "error",
      eqeqeq: ["error", "smart"],
      // GUIDANCE.md Code: "no TODOs".
      "no-warning-comments": ["error", { terms: ["todo", "fixme", "xxx", "hack"] }],
    },
  },
  {
    // Warnings: GUIDANCE.md Code rules whose hits are often correct code. They never block: the
    // edit hook shows them to Claude, and pre-commit runs with --quiet. python_warnings.py checks
    // the same rules in Python.
    plugins: { twelveword: { rules: { "banned-name": bannedName } } },
    rules: {
      "max-lines-per-function": ["warn", { max: 30, skipBlankLines: true, skipComments: true }],
      "max-lines": ["warn", { max: 300, skipBlankLines: true, skipComments: true }],
      "twelveword/banned-name": "warn",
      // console.warn and console.error are the server log on Workers. CLI scripts print with
      // console.log on purpose, so this one stays a warning.
      "no-console": ["warn", { allow: ["warn", "error"] }],
    },
  },
  {
    files: ["**/*.ts", "**/*.tsx"],
    rules: {
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/ban-ts-comment": ["error", { "ts-expect-error": "allow-with-description" }],
    },
  },
  {
    // Every backend call goes through src/api/. Route handlers and middleware proxy the backend.
    files: ["**/src/**"],
    ignores: [
      "**/src/api/**",
      "**/route.{js,jsx,mjs,cjs,ts,tsx}",
      "**/middleware.{js,jsx,mjs,cjs,ts,tsx}",
      "**/proxy.{js,jsx,mjs,cjs,ts,tsx}",
    ],
    rules: {
      "no-restricted-globals": [
        "error",
        { name: "fetch", message: "Call the backend through a module in src/api/." },
      ],
    },
  },
];
