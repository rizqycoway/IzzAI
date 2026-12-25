// Usage: node --env-file=.env.local scripts/make-admin.mjs you@example.com
import { createClient } from "@supabase/supabase-js";
const email = process.argv[2]?.toLowerCase();
const { SUPABASE_URL, SUPABASE_SECRET_KEY } = process.env;
if (!email || !SUPABASE_URL || !SUPABASE_SECRET_KEY) {
  console.error("Usage: node --env-file=.env.local scripts/make-admin.mjs you@example.com");
  process.exit(1);
}
const db = createClient(SUPABASE_URL, SUPABASE_SECRET_KEY, { auth: { persistSession: false } });
const { data, error } = await db.from("profiles").update({ role: "admin" }).eq("email", email).select("email");
if (error) { console.error(error.message); process.exit(1); }
if (!data.length) { console.error(`No account for ${email}. Sign up in the app first.`); process.exit(1); }
console.log(`${email} is now an administrator.`);
