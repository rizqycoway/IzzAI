// A local stand-in with Gemini's request format, for tests only. The app never uses it in production:
// private hosts are refused unless ALLOW_PRIVATE_PROVIDER_HOSTS=true and NODE_ENV isn't "production".
import { createServer } from "node:http";
import sharp from "sharp";
const SIZES = { "9:16": [576, 1024], "16:9": [1024, 576], "1:1": [800, 800], "4:5": [720, 900] };
export const seen = [];
export async function picture(ratio, n) {
  const [w, h] = SIZES[ratio] ?? [800, 800]; const hue = (n * 47) % 360;
  return sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="hsl(${hue},45%,62%)"/><stop offset="1" stop-color="hsl(${hue + 40},35%,22%)"/></linearGradient></defs><rect width="100%" height="100%" fill="url(#g)"/><circle cx="${w * 0.65}" cy="${h * 0.3}" r="${w * 0.13}" fill="#f8e6c0" opacity=".85"/><path d="M0 ${h * 0.7} Q ${w * 0.3} ${h * 0.55} ${w * 0.6} ${h * 0.72} T ${w} ${h * 0.66} V ${h} H 0Z" fill="#1d1a1a" opacity=".75"/></svg>`)).png().toBuffer();
}
let count = 0;
export const stub = createServer(async (req, res) => {
  const chunks = []; for await (const c of req) chunks.push(c);
  const reply = (status, body) => { res.writeHead(status, { "Content-Type": "application/json" }); res.end(JSON.stringify(body)); };
  const error = (code, status, message) => reply(code, { error: { code, status, message } });
  const key = req.headers["x-goog-api-key"] ?? "";
  if (!key.startsWith("stub-good-")) return error(400, "INVALID_ARGUMENT", "API key not valid. Please pass a valid API key.");
  if (req.method === "GET") return reply(200, req.url.includes("?") ? { models: [{ name: "models/gemini-nano-banana-3", displayName: "Nano Banana 3", supportedGenerationMethods: ["generateContent"] }] } : { name: req.url.slice(1) });
  const body = JSON.parse(Buffer.concat(chunks)); const text = body.contents[0].parts[0].text;
  seen.push({ url: req.url, key, body });
  if (body.generationConfig.responseMimeType) return reply(200, { candidates: [{ content: { parts: [{ text: JSON.stringify(text.startsWith("Rewrite") ? { prompt: "A richer prompt with dawn light", negative_prompt: "text" } : text.startsWith("Suggest story") ? { ideas: [{ title: "Peta lama", idea: "Seorang budak menemui peta." }] } : text.startsWith("Suggest short") ? { titles: ["Peta Nenek"] } : {
    title: "Peta Nenek", outline: "Seorang budak mencari harta.", main_prompt: "A child with an old map", negative_prompt: "text", characters: [{ name: "Adam", hair: "short black hair", clothing: "red shirt", age: "10" }],
    scenes: ["Loteng", "Sungai", "Harta"].map((title, i) => ({ title, description: `Adam di ${title}`, image_prompt: `Adam, scene ${i}`, camera_angle: "wide", lighting: "soft", narration: "Adam berjalan.", characters: ["Adam"] })) }) }] } }] });
  if (text.includes("BLOCKME")) return reply(200, { promptFeedback: { blockReason: "SAFETY" } });
  if (text.includes("FAILME") && key === "stub-good-primary-key") return error(503, "UNAVAILABLE", "The model is overloaded.");
  if (text.includes("SLOW")) await new Promise((r) => setTimeout(r, 4000));
  const png = await picture(body.generationConfig.imageConfig?.aspectRatio, ++count);
  reply(200, { candidates: [{ content: { parts: [{ inlineData: { mimeType: "image/png", data: png.toString("base64") } }] } }] });
});
if (process.argv[1] === import.meta.filename) stub.listen(9800, () => console.log("stub on 9800"));
