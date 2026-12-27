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
      "array-callback-return": "error",
      "no-eval": "error",
      "no-implied-eval": "error",
      "no-new-func": "error",
      "no-self-compare": "error",
      "no-shadow": "error",
      "no-template-curly-in-string": "error",
      "no-unmodified-loop-condition": "error",
      "no-unreachable-loop": "error",
      "no-unused-expressions": "error",
      "require-atomic-updates": "error",
      // An AI writes the cases from web pages, so its text must never become HTML.
      "no-restricted-syntax": ["error",
        { selector: "AssignmentExpression[left.property.name=/^(innerHTML|outerHTML|srcdoc)$/][right.type!='Literal']", message: "Use textContent, or build the element." },
        { selector: "AssignmentExpression[left.property.value=/^(innerHTML|outerHTML|srcdoc)$/]", message: "Use textContent, or build the element." },
        { selector: "CallExpression[callee.property.name=/^(insertAdjacentHTML|write|writeln|setHTMLUnsafe|createContextualFragment|parseFromString)$/]", message: "Use textContent, or build the element." },
      ],
    },
  },
  { files: ["prototype/*.js"], languageOptions: { sourceType: "script", globals: globals.browser } },
  { files: ["**/*.mjs"], languageOptions: { globals: globals.nodeBuiltin } },
];
