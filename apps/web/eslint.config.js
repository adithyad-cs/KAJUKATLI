import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import globals from "globals";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist", "dist-snapshot", "public-snapshot", "playwright-report", "test-results"] },
  {
    files: ["**/*.{ts,tsx}"],
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    languageOptions: { ecmaVersion: 2022, globals: globals.browser },
    plugins: { "react-hooks": reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      // Design tokens only (DESIGN_SYSTEM §12): no raw hex colours in components; tokens live in src/styles.
      "no-restricted-syntax": [
        "error",
        { selector: "Literal[value=/^#[0-9a-fA-F]{6}$/]", message: "Use design tokens (src/styles/tokens.css or src/lib/colors.ts)." },
      ],
    },
  },
  { files: ["src/lib/colors.ts", "src/features/landing/**"], rules: { "no-restricted-syntax": "off" } },
);
