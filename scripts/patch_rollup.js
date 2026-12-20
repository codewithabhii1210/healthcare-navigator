// scripts/patch_rollup.js
// On Windows systems with Smart App Control / WDAC, unsigned native .node addons
// are blocked with ERR_DLOPEN_FAILED. This script patches rollup to gracefully
// fall back to @rollup/wasm-node WebAssembly bindings so builds run without error.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const nativePath = path.resolve(__dirname, '../frontend/node_modules/rollup/dist/native.js');

if (fs.existsSync(nativePath)) {
  let content = fs.readFileSync(nativePath, 'utf8');
  if (!content.includes("@rollup/wasm-node/dist/wasm-node/bindings_wasm.js")) {
    content = content.replace(
      /const requireWithFriendlyError = id => \{[\s\S]*?try \{[\s\S]*?return require\(id\);[\s\S]*?\} catch \(error\) \{/,
      `const requireWithFriendlyError = id => {
\ttry {
\t\treturn require(id);
\t} catch (error) {
\t\ttry {
\t\t\tconst wasm = require('@rollup/wasm-node/dist/wasm-node/bindings_wasm.js');
\t\t\treturn {
\t\t\t\t...wasm,
\t\t\t\tparseAsync: async (code, allow) => wasm.parse(code, allow),
\t\t\t};
\t\t} catch (e) {}`
    );
    fs.writeFileSync(nativePath, content, 'utf8');
    console.log('[patch_rollup] Applied @rollup/wasm-node fallback to rollup.');
  } else {
    console.log('[patch_rollup] Rollup already patched for WASM fallback.');
  }
}
