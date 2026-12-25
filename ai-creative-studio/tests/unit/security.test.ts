import { randomBytes } from "node:crypto";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { lastFour, openSecret, sealSecret } from "@/lib/security/crypto";
import { assertPublicUrl, isPublicAddress } from "@/lib/security/outbound";
import { redact } from "@/lib/security/redact";

const key = () => randomBytes(32).toString("base64");
beforeEach(() => vi.stubEnv("CREDENTIALS_ENCRYPTION_KEY", key()));
afterEach(() => vi.unstubAllEnvs());

describe("stored keys", () => {
  it("round-trips and never contains the plain key", () => {
    const sealed = sealSecret("AIza-very-secret", "p1");
    expect(JSON.stringify(sealed)).not.toContain("very-secret");
    expect(openSecret(sealed, "p1")).toBe("AIza-very-secret");
  });
  it("refuses a row moved to another provider, or altered", () => {
    const sealed = sealSecret("secret-value", "p1");
    expect(() => openSecret(sealed, "p2")).toThrow();
    expect(() => openSecret({ ...sealed, ciphertext: Buffer.from("tampered").toString("base64") }, "p1")).toThrow();
  });
  it("opens with the previous encryption key during rotation, and not without it", () => {
    const old = process.env.CREDENTIALS_ENCRYPTION_KEY!;
    const sealed = sealSecret("secret-value", "p1");
    vi.stubEnv("CREDENTIALS_ENCRYPTION_KEY", key());
    expect(() => openSecret(sealed, "p1")).toThrow(/unknown encryption key/);
    vi.stubEnv("CREDENTIALS_ENCRYPTION_KEY_PREVIOUS", old);
    expect(openSecret(sealed, "p1")).toBe("secret-value");
  });
  it("rejects a key of the wrong length", () => { vi.stubEnv("CREDENTIALS_ENCRYPTION_KEY", "c2hvcnQ="); expect(() => sealSecret("x", "p")).toThrow(/32 bytes/); });
  it("masks short keys completely", () => { expect(lastFour("12345678")).toBe(""); expect(lastFour("0123456789abcdef")).toBe("cdef"); });
});

describe("outbound addresses", () => {
  it.each(["127.0.0.1", "10.1.2.3", "169.254.169.254", "172.20.0.1", "192.168.1.1", "100.64.1.1", "0.0.0.0", "::1", "fd00::1", "fe80::1", "::ffff:127.0.0.1", "2002:7f00:1::"])("blocks %s", (ip) => expect(isPublicAddress(ip)).toBe(false));
  it.each(["8.8.8.8", "2607:f8b0:4004:800::200e"])("allows %s", (ip) => expect(isPublicAddress(ip)).toBe(true));
  it.each(["http://api.example.com", "https://localhost/x", "https://user:pw@example.com", "https://169.254.169.254/latest", "https://[::1]/", "https://2130706433/", "https://db.internal/", "file:///etc/passwd", "nope"])("refuses %s", (u) => expect(() => assertPublicUrl(u)).toThrow());
  it("allows a public https address", () => expect(assertPublicUrl("https://api.example.com/v1").host).toBe("api.example.com"));
  it("never honours the local-testing switch in production", () => {
    vi.stubEnv("ALLOW_PRIVATE_PROVIDER_HOSTS", "true"); vi.stubEnv("NODE_ENV", "production");
    expect(() => assertPublicUrl("http://127.0.0.1:9000")).toThrow();
  });
});

it("redacts keys from text that is logged or shown", () => {
  const out = redact("key AIzaSyA1234567890abcdefghijk, Bearer abc.def.ghijkl, sk-proj-abcdefgh12345, custom my-own-secret ?key=zzz", ["my-own-secret"]);
  for (const s of ["AIzaSy", "abc.def", "sk-proj", "my-own-secret", "zzz"]) expect(out).not.toContain(s);
});
