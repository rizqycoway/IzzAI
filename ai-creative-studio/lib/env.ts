import "server-only";

const required = ["SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY", "CREDENTIALS_ENCRYPTION_KEY", "APP_URL"] as const;

export function missingEnv(): string[] {
  return required.filter((name) => !process.env[name]);
}

function read(name: (typeof required)[number]): string {
  const value = process.env[name];
  if (!value) throw new Error(`Missing environment variable ${name}. See .env.example.`);
  return value;
}

// Getters, so a build without secrets works and errors name the variable.
export const env = {
  get supabaseUrl() { return read("SUPABASE_URL"); },
  get supabasePublishableKey() { return read("SUPABASE_PUBLISHABLE_KEY"); },
  get supabaseSecretKey() { return read("SUPABASE_SECRET_KEY"); },
  get encryptionKey() { return read("CREDENTIALS_ENCRYPTION_KEY"); },
  get previousEncryptionKey() { return process.env.CREDENTIALS_ENCRYPTION_KEY_PREVIOUS || null; },
  get appUrl() { return read("APP_URL").replace(/\/$/, ""); },
  get cronSecret() { return process.env.CRON_SECRET || null; },
  /** Local tests against a stub provider. Never honoured in a production build. */
  get allowPrivateProviderHosts() {
    return process.env.NODE_ENV !== "production" && process.env.ALLOW_PRIVATE_PROVIDER_HOSTS === "true";
  },
  /** For hosts whose only way out is an HTTPS proxy. */
  get useOutboundProxy() { return process.env.PROVIDER_USE_ENV_PROXY === "true"; },
};
