// Rules that catch mistakes, and only the style the code already has. Long lines and dense code are left alone.
import js from "@eslint/js";
import stylistic from "@stylistic/eslint-plugin";
import globals from "globals";

const style = {
  "@stylistic/eol-last": "error",
  "@stylistic/indent": ["error", 2, { ignoredNodes: ["ConditionalExpression *"] }], // chains of ? : are lined up by hand
  "@stylistic/no-tabs": "error",
  "@stylistic/no-trailing-spaces": "error",
  "@stylistic/quotes": ["error", "double", { avoidEscape: true }],
  "@stylistic/semi": "error",
};

export default [
  { ignores: [".venv/", "test-results/"] },
  js.configs.recommended,
  {
    plugins: { "@stylistic": stylistic },
    linterOptions: { reportUnusedDisableDirectives: "error" },
    rules: {
      ...style,
      eqeqeq: ["error", "always", { null: "ignore" }], // != null also catches undefined, on purpose
      "no-var": "error",
      "prefer-const": "error",
    },
  },
  { files: ["prototype/*.js"], languageOptions: { sourceType: "script", globals: globals.browser } },
  { files: ["**/*.mjs"], languageOptions: { globals: globals.nodeBuiltin } },
];
