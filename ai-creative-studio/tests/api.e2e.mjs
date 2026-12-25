// Drives the running app over HTTP against a local Supabase and the stub provider.
// Needs: supabase start, .env.local with ALLOW_PRIVATE_PROVIDER_HOSTS=true, npm run dev. Then: npm run test:e2e
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { createClient } from "@supabase/supabase-js";
import { picture, seen, stub } from "./stub-provider.mjs";

const { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY, APP_URL, CRON_SECRET } = process.env;
assert.match(SUPABASE_URL, /127\.0\.0\.1|localhost/, "these tests write data, so they only run against a local Supabase");
const service = createClient(SUPABASE_URL, SUPABASE_SECRET_KEY, { auth: { persistSession: false } });
const PW = "ujian-lokal-123"; const run = Date.now();
const PRIMARY = "stub-good-primary-key", SECOND = "stub-good-second-key1";

function person(email) {
  const jar = new Map();
  const call = async (method, path, body, headers = {}) => {
    const r = await fetch(APP_URL + path, { method, redirect: "manual", headers: { Origin: APP_URL, Cookie: [...jar].map(([k, v]) => `${k}=${v}`).join("; "), ...(body ? { "Content-Type": "application/json" } : {}), ...headers }, body: body && JSON.stringify(body) });
    for (const c of r.headers.getSetCookie()) { const [pair] = c.split(";"); const i = pair.indexOf("="); if (/max-age=0/i.test(c)) jar.delete(pair.slice(0, i)); else jar.set(pair.slice(0, i), pair.slice(i + 1)); }
    const text = await r.text(); let data = text; try { data = JSON.parse(text); } catch {}
    return { status: r.status, data, text, headers: r.headers };
  };
  const ok = async (...a) => { const r = await call(...a); assert.equal(r.status, 200, `${a[0]} ${a[1]}: ${r.text.slice(0, 300)}`); return r.data; };
  return { email, call, ok, jar };
}
const admin = person(`admin-${run}@example.com`), ana = person(`ana-${run}@example.com`), ben = person(`ben-${run}@example.com`), guest = person("");
const generate = (who, body) => who.ok("POST", "/api/generate", { idempotencyKey: crypto.randomUUID(), ...body });
const settle = async (who, id) => { for (let i = 0; i < 80; i++) { const [j] = await who.ok("GET", `/api/jobs?ids=${id}`); if (!["queued", "processing"].includes(j.status)) return j; await new Promise((r) => setTimeout(r, 250)); } throw new Error("job never settled"); };
const s = {};

before(async () => {
  await new Promise((r) => stub.listen(9800, r));
  await service.from("api_providers").delete().not("id", "is", null);
  await service.from("rate_limits").delete().not("bucket", "is", null);
  await service.from("system_settings").update({ daily_image_quota: 100, signups_open: true }).eq("id", 1);
  for (const p of [admin, ana, ben]) await p.ok("POST", "/api/auth/signup", { email: p.email, password: PW, displayName: p.email.split("-")[0] });
  await service.from("profiles").update({ role: "admin" }).eq("email", admin.email);
});
after(() => stub.close());

test("signed-out visitors get nothing", async () => {
  for (const p of ["/api/me", "/api/media", "/api/projects", "/api/admin/providers"]) assert.equal((await guest.call("GET", p)).status, 401, p);
  assert.equal((await guest.call("GET", "/dashboard")).status, 307);
  assert.equal((await guest.call("POST", "/api/auth/login", { email: ana.email, password: "salah-123" })).status, 401);
});
test("session cookies can't be read by scripts, and other origins are refused", async () => {
  const p = person(ana.email); const r = await p.call("POST", "/api/auth/login", { email: ana.email, password: PW });
  assert.equal(r.status, 200); assert.ok(r.headers.getSetCookie().every((c) => /httponly/i.test(c)));
  assert.equal((await ana.call("POST", "/api/projects", { title: "x" }, { Origin: "https://evil.example" })).status, 403);
});
test("only administrators reach API management", async () => {
  for (const [m, p, b] of [["GET", "/api/admin/providers"], ["POST", "/api/admin/providers", {}], ["GET", "/api/admin/overview"], ["PATCH", "/api/admin/settings", { signups_open: false }]]) assert.equal((await ana.call(m, p, b)).status, 403, p);
  const db = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, { auth: { persistSession: false } });
  const { data } = await db.auth.signInWithPassword({ email: ana.email, password: PW }); s.anaDb = db; s.anaId = data.user.id;
  assert.ok((await db.from("profiles").update({ role: "admin" }).eq("id", s.anaId).select()).error, "a user must not raise their own role");
  assert.equal((await service.from("profiles").select("role").eq("id", s.anaId).single()).data.role, "user");
});
test("no provider: says so instead of pretending", async () => {
  const r = await ana.call("POST", "/api/generate", { prompt: "a cat", idempotencyKey: crypto.randomUUID() }); assert.ok(r.status >= 400); assert.ok(r.data.error.text.ms);
});

const gemini = (name, key) => ({ name, adapter_type: "gemini", categories: ["image_generation", "image_editing", "text_generation"], base_url: "http://127.0.0.1:9800/v1beta", auth_type: "header", auth_header: "x-goog-api-key", api_key: key,
  models: [{ model_id: "gemini-nano-banana-3", tasks: ["text_to_image", "image_to_image"], ratios: ["9:16", "16:9", "1:1", "4:5"], max_references: 8, max_outputs: 4, is_default: true }, { model_id: "gemini-3.8-flash", tasks: ["text"], is_default: true }] });
test("a wrong key is saved as failed, not connected", async () => {
  const r = await admin.ok("POST", "/api/admin/providers", gemini("Salah", "stub-bad-key-123456")); assert.equal(r.test.ok, false); assert.equal(r.provider.status, "error"); assert.equal(r.provider.isDefaultImage, false);
  await admin.ok("DELETE", `/api/admin/providers/${r.provider.id}`);
});
test("a working key connects, becomes the default and is never sent back", async () => {
  const r = await admin.call("POST", "/api/admin/providers", gemini("Gemini", PRIMARY)); assert.equal(r.status, 200, r.text);
  assert.equal(r.data.provider.status, "connected"); assert.equal(r.data.provider.isDefaultImage, true); s.provider = r.data.provider;
  for (const x of [r.text, (await admin.call("GET", "/api/admin/providers")).text, (await ana.call("GET", "/api/providers")).text, (await admin.call("GET", "/api-manager")).text]) { assert.ok(!x.includes(PRIMARY)); assert.ok(!x.includes("ciphertext")); }
  const row = (await service.from("api_credentials").select("*").eq("provider_id", s.provider.id).single()).data; assert.ok(!JSON.stringify(row).includes("primary"));
  const direct = await s.anaDb.from("api_credentials").select("*"); assert.ok(direct.error || direct.data.length === 0);
});
test("rotation keeps the old key when the new one is refused", async () => {
  const url = `/api/admin/providers/${s.provider.id}/credential`;
  assert.equal((await admin.call("PUT", url, { api_key: "stub-bad-key-123456" })).status, 422);
  assert.equal((await admin.ok("POST", `/api/admin/providers/${s.provider.id}/test`, {})).ok, true);
  await admin.ok("PUT", url, { api_key: PRIMARY });
  assert.equal((await admin.ok("GET", "/api/admin/providers")).providers[0].credential.version, 2);
});
test("text to image: stored privately, cost unknown", async () => {
  const { jobId } = await generate(ana, { prompt: "Jeti kayu waktu subuh", ratio: "9:16", count: 2 }); const j = await settle(ana, jobId);
  assert.equal(j.status, "succeeded"); assert.equal(j.images.length, 2); assert.equal(j.cost, null); assert.equal(j.images[0].height > j.images[0].width, true); s.image = j.images[0];
  assert.equal((await fetch(j.images[0].url)).status, 200);
  assert.notEqual((await fetch(j.images[0].url.split("?")[0].replace("/sign/", "/public/"))).status, 200);
});
test("double press creates one job", async () => {
  const key = crypto.randomUUID(); const send = (k) => ana.ok("POST", "/api/generate", { prompt: "SLOW sekali", idempotencyKey: k });
  const same = await Promise.all([send(key), send(key), send(crypto.randomUUID())]); assert.equal(new Set(same.map((x) => x.jobId)).size, 1); await settle(ana, same[0].jobId);
});
test("cancel stops a running job", async () => {
  const { jobId } = await generate(ana, { prompt: "SLOW batal" }); await ana.ok("POST", `/api/jobs/${jobId}`, { action: "cancel" }); assert.equal((await settle(ana, jobId)).status, "cancelled");
});
test("other people can't see or use an image", async () => {
  assert.equal((await ben.call("GET", `/api/media/${s.image.id}`)).status, 404); assert.equal((await ben.call("DELETE", `/api/media/${s.image.id}`)).status, 404); assert.equal((await ben.call("GET", `/api/media/${s.image.id}/download`)).status, 404);
  assert.equal((await ben.call("POST", "/api/generate", { prompt: "x", referenceIds: [s.image.id], idempotencyKey: crypto.randomUUID() })).status, 404); assert.equal((await ben.ok("GET", "/api/media")).total, 0);
});
test("edits add versions and leave the original alone", async () => {
  const bytes = Buffer.from(await (await fetch(s.image.url)).arrayBuffer()); const t = await ana.ok("POST", `/api/media/${s.image.id}/transform`, { crop: { x: 0, y: 0, width: 1, height: 0.5 } });
  assert.equal(t.version, 2); assert.equal(t.height, Math.round(s.image.height / 2)); assert.equal((await ana.ok("POST", `/api/media/${s.image.id}/transform`, { rotate: 90 })).width, s.image.height);
  const { jobId } = await generate(ana, { prompt: "Tukar latar", sourceId: s.image.id }); const j = await settle(ana, jobId); assert.equal(j.images[0].version, 4);
  assert.ok(seen.at(-1).body.contents[0].parts[1].inlineData.data.length > 100, "the source image is sent"); const now = (await ana.ok("GET", `/api/media/${s.image.id}`)); assert.equal(now.versions.length, 4);
  assert.ok(bytes.equals(Buffer.from(await (await fetch(now.asset.url)).arrayBuffer())));
});
test("uploads are checked by content", async () => {
  const send = async (bytes) => { const slot = await ana.ok("POST", "/api/media/upload", { mime: "image/png", bytes: bytes.length }); await fetch(slot.url, { method: "PUT", headers: { "Content-Type": "image/png" }, body: bytes }); return { slot, r: await ana.call("PUT", "/api/media/upload", { path: slot.path, title: "rujukan" }) }; };
  const good = await send(await picture("1:1", 1)); assert.equal(good.r.status, 200, good.r.text); s.upload = good.r.data; assert.equal((await send(Buffer.from("<svg onload=alert(1)>"))).r.status, 415);
  const slot = await ana.ok("POST", "/api/media/upload", { mime: "image/png", bytes: 10 }); assert.ok((await ben.call("PUT", "/api/media/upload", { path: slot.path, title: "x" })).status >= 400);
});
test("projects, characters and scenes work together", async () => {
  const story = await ana.ok("POST", "/api/assist", { action: "story", idea: "Peta lama", category: "fiction", style: "2d", ratio: "16:9", sceneCount: 3, language: "ms" }); assert.equal(story.scenes.length, 3);
  const c = await ana.ok("POST", "/api/characters", { ...story.characters[0], style: "2d" }); await ana.ok("PUT", `/api/characters/${c.id}/cover`, { assetId: s.upload.id });
  const p = await ana.ok("POST", "/api/projects", { title: story.title, ratio: "16:9", style: "2d" }); s.project = p.id;
  const { ids } = await ana.ok("POST", `/api/projects/${p.id}/scenes`, { scenes: story.scenes.map(({ characters: _, ...x }) => ({ ...x, character_ids: [c.id] })) });
  await ana.ok("PUT", `/api/projects/${p.id}/scenes`, { ids: [ids[2], ids[0], ids[1]] }); await ana.ok("PATCH", `/api/scenes/${ids[0]}`, { title: "Baru" }); await ana.ok("POST", `/api/scenes/${ids[0]}/duplicate`, {});
  const { jobId } = await generate(ana, { sceneId: ids[2] }); assert.equal((await settle(ana, jobId)).status, "succeeded"); const sent = seen.at(-1).body.contents[0].parts; assert.match(sent[0].text, /Adam \(age: 10; hair: short black hair/); assert.equal(sent.length, 2, "the character's main image goes along");
  const full = await ana.ok("GET", `/api/projects/${p.id}`); assert.deepEqual(full.scenes.map((x) => x.id === ids[2] ? "c" : x.title), ["c", "Baru", full.scenes[2].title, full.scenes[3].title]); assert.ok(full.scenes[0].image);
  assert.equal((await ben.call("GET", `/api/projects/${p.id}`)).status, 404); assert.equal((await ben.call("PATCH", `/api/scenes/${ids[0]}`, { title: "curi" })).status, 404); assert.equal((await ben.call("PATCH", `/api/characters/${c.id}`, { name: "curi" })).status, 404);
  const other = await ben.ok("POST", "/api/projects", { title: "Ben" }); assert.notEqual((await ben.call("POST", `/api/projects/${other.id}/scenes`, { scenes: [{ character_ids: [c.id] }] })).status, 200); assert.notEqual((await ben.call("POST", `/api/projects/${other.id}/scenes`, { scenes: [{ image_asset_id: s.image.id }] })).status, 200);
});
test("switching provider asks first, unless allowed", async () => {
  s.second = (await admin.ok("POST", "/api/admin/providers", gemini("Kedua", SECOND))).provider; const { jobId } = await generate(ana, { prompt: "FAILME satu" }); let j = await settle(ana, jobId);
  assert.equal(j.status, "awaiting_approval"); assert.equal(j.fallback.provider, "Kedua"); assert.ok(!seen.some((x) => x.key === SECOND));
  await ana.ok("POST", `/api/jobs/${jobId}`, { action: "approve_fallback" }); j = await settle(ana, jobId); assert.equal(j.status, "succeeded"); assert.equal(j.provider, "Kedua");
  const no = await generate(ana, { prompt: "FAILME dua" }); await settle(ana, no.jobId); await ana.ok("POST", `/api/jobs/${no.jobId}`, { action: "decline_fallback" }); assert.ok(["failed", "cancelled"].includes((await settle(ana, no.jobId)).status));
  await ana.ok("PATCH", "/api/me", { auto_fallback: true }); const auto = await generate(ana, { prompt: "FAILME tiga" }); j = await settle(ana, auto.jobId); assert.equal(j.status, "succeeded"); assert.equal(j.provider, "Kedua");
});
test("a content refusal is final", async () => { const j = await settle(ana, (await generate(ana, { prompt: "BLOCKME" })).jobId); assert.equal(j.status, "failed"); assert.match(j.error.text.en, /content|safety|polic/i); assert.equal(j.fallback, null); });
test("moving a provider to another host drops its key", async () => {
  const r = await admin.ok("PATCH", `/api/admin/providers/${s.second.id}`, { base_url: "http://localhost:9801/v1beta" }); assert.equal(r.credential, null); await admin.ok("DELETE", `/api/admin/providers/${s.second.id}`);
});
test("quotas and suspension hold", async () => {
  const list = (await admin.ok("GET", "/api/admin/overview?days=7")); const u = list.users.find((x) => x.email === ben.email); assert.ok(Number(list.users.find((x) => x.email === ana.email).images) > 0); assert.ok(list.failed.length > 0); assert.equal(list.byDay.length, 7);
  await admin.ok("PATCH", `/api/admin/users/${u.id}`, { daily_image_quota: 2 }); const burst = await Promise.all([1, 2, 3, 4].map((n) => ben.call("POST", "/api/generate", { prompt: `serentak ${n}`, idempotencyKey: crypto.randomUUID() }))); assert.equal(burst.filter((r) => r.status === 200).length, 2, burst.map((r) => r.text).join());
  await admin.ok("PATCH", `/api/admin/users/${u.id}`, { is_suspended: true }); assert.ok([401, 403].includes((await ben.call("GET", "/api/me")).status));
});
test("gallery search, rename, move, duplicate, download, delete", async () => {
  await ana.ok("PATCH", `/api/media/${s.image.id}`, { title: "Subuh unik", project_id: s.project }); const found = await ana.ok("GET", "/api/media?search=subuh%20unik"); assert.equal(found.total, 1);
  const copy = await ana.ok("POST", `/api/media/${s.upload.id}/duplicate`, {}); assert.equal((await ana.call("GET", `/api/media/${s.upload.id}/download`)).status < 400, true); await ana.ok("DELETE", `/api/media/${copy.id}`); assert.equal((await ana.call("GET", `/api/media/${copy.id}`)).status, 404);
  assert.equal((await ana.call("GET", "/api/media?search=" + encodeURIComponent("x),id.neq.(0"))).status, 200);
});
test("cron needs its secret, and resumes a job whose worker vanished", async () => {
  assert.equal((await guest.call("GET", "/api/cron")).status, 401);
  const { jobId } = await generate(ana, { prompt: "Pulih" }); await settle(ana, jobId); await service.from("generation_jobs").update({ status: "processing", lease_until: "2020-01-01", submitted_at: "2020-01-01", external_ref: null, finished_at: null }).eq("id", jobId); const calls = seen.length;
  await guest.ok("GET", "/api/cron", null, { Authorization: `Bearer ${CRON_SECRET}` }); const j = await settle(ana, jobId); assert.equal(j.status, "failed"); assert.equal(seen.length, calls, "it must not be sent (and charged) twice");
});
