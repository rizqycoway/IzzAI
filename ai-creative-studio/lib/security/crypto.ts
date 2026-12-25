import "server-only";
import { createCipheriv, createDecipheriv, createHash, randomBytes } from "node:crypto";
import { env } from "../env";

export type SealedSecret = { ciphertext: string; iv: string; auth_tag: string; key_id: string };

function parseKey(encoded: string): { key: Buffer; id: string } {
  const key = Buffer.from(encoded, "base64");
  if (key.length !== 32) throw new Error("CREDENTIALS_ENCRYPTION_KEY must be 32 bytes in base64. Run: npm run generate-key");
  return { key, id: createHash("sha256").update(key).digest("hex").slice(0, 12) };
}

/** AES-256-GCM. The provider id is authenticated too, so a row can't be moved to another provider. */
export function sealSecret(plain: string, providerId: string): SealedSecret {
  const { key, id } = parseKey(env.encryptionKey);
  const iv = randomBytes(12);
  const cipher = createCipheriv("aes-256-gcm", key, iv).setAAD(Buffer.from(providerId));
  const ciphertext = Buffer.concat([cipher.update(plain, "utf8"), cipher.final()]);
  return { ciphertext: ciphertext.toString("base64"), iv: iv.toString("base64"), auth_tag: cipher.getAuthTag().toString("base64"), key_id: id };
}

export function openSecret(sealed: SealedSecret, providerId: string): string {
  const keys = [env.encryptionKey, env.previousEncryptionKey].filter((k): k is string => !!k).map(parseKey);
  const match = keys.find((k) => k.id === sealed.key_id);
  if (!match) throw new Error("Credential was sealed with an unknown encryption key");
  const decipher = createDecipheriv("aes-256-gcm", match.key, Buffer.from(sealed.iv, "base64"))
    .setAAD(Buffer.from(providerId))
    .setAuthTag(Buffer.from(sealed.auth_tag, "base64"));
  return Buffer.concat([decipher.update(Buffer.from(sealed.ciphertext, "base64")), decipher.final()]).toString("utf8");
}

/** Short keys reveal nothing: four visible characters of eight would be half the secret. */
export const lastFour = (secret: string) => (secret.length >= 16 ? secret.slice(-4) : "");
