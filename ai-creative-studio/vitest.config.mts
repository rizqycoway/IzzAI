import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";
const at = (p: string) => fileURLToPath(new URL(p, import.meta.url));
export default defineConfig({ resolve: { alias: { "@": at("."), "server-only": at("tests/empty.ts") } }, test: { include: ["tests/unit/**/*.test.ts"] } });
