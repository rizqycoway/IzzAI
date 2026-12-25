import "server-only";
import { lookup } from "node:dns";
import { BlockList, isIP } from "node:net";
import { Agent, EnvHttpProxyAgent, fetch as undiciFetch, type Dispatcher, type RequestInit, type Response } from "undici";
import { env } from "../env";

const blocked = new BlockList();
for (const [net, bits] of [
  ["0.0.0.0", 8], ["10.0.0.0", 8], ["100.64.0.0", 10], ["127.0.0.0", 8], ["169.254.0.0", 16], ["172.16.0.0", 12],
  ["192.0.0.0", 24], ["192.0.2.0", 24], ["192.88.99.0", 24], ["192.168.0.0", 16], ["198.18.0.0", 15],
  ["198.51.100.0", 24], ["203.0.113.0", 24], ["224.0.0.0", 4], ["240.0.0.0", 4],
] as const) blocked.addSubnet(net, bits, "ipv4");
// Only global unicast (2000::/3) is reachable; these are the special ranges inside it.
for (const [net, bits] of [["2001:db8::", 32], ["2002::", 16], ["2001::", 32]] as const) blocked.addSubnet(net, bits, "ipv6");

export function isPublicAddress(address: string): boolean {
  const family = isIP(address);
  if (family === 4) return !blocked.check(address, "ipv4");
  if (family === 6) return /^[23][0-9a-f]{3}:/i.test(address) && !blocked.check(address, "ipv6");
  return false;
}

/** Shape check: https, no credentials in the URL, no literal private address. */
export function assertPublicUrl(raw: string): URL {
  let url: URL;
  try { url = new URL(raw); } catch { throw new Error("Not a valid URL"); }
  if (env.allowPrivateProviderHosts) return url;
  if (url.protocol !== "https:") throw new Error("Only https:// URLs are allowed");
  if (url.username || url.password) throw new Error("URLs must not contain credentials");
  const host = url.hostname.replace(/^\[|\]$/g, "");
  if (isIP(host) ? !isPublicAddress(host) : !host.includes(".") || /\.(local|internal|localhost|lan|home\.arpa)$/i.test(host)) {
    throw new Error("Private and internal addresses are not allowed");
  }
  return url;
}

let dispatcher: Dispatcher | undefined;
function outboundDispatcher(): Dispatcher {
  const timeouts = { headersTimeout: 280_000, bodyTimeout: 280_000 };
  dispatcher ??= env.useOutboundProxy
    ? new EnvHttpProxyAgent(timeouts)
    : new Agent({
        ...timeouts,
        connect: {
          // Checked at connect time on the address actually used, so DNS rebinding can't slip past.
          lookup(hostname, options, callback) {
            lookup(hostname, { ...options, all: true }, (error, addresses) => {
              if (error) return callback(error, "", 0);
              const list = addresses as unknown as { address: string; family: number }[];
              if (!env.allowPrivateProviderHosts && !list.every((a) => isPublicAddress(a.address))) {
                return callback(Object.assign(new Error("Host resolves to a private address"), { code: "EPRIVATE" }), "", 0);
              }
              if (options.all) return (callback as unknown as (e: null, a: typeof list) => void)(null, list);
              callback(null, list[0].address, list[0].family);
            });
          },
        },
      });
  return dispatcher;
}

/** Every request to a provider goes through here. Redirects are never followed implicitly. */
export async function outboundFetch(raw: string, init: RequestInit = {}): Promise<Response> {
  const url = assertPublicUrl(raw);
  return undiciFetch(url, { ...init, redirect: "manual", dispatcher: outboundDispatcher() });
}

async function readCapped(response: Response, maxBytes: number): Promise<Buffer> {
  const chunks: Uint8Array[] = [];
  let size = 0;
  for await (const chunk of response.body ?? []) {
    size += chunk.byteLength;
    if (size > maxBytes) throw new Error("File is larger than allowed");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

/** Downloads a result file. Sends no credentials, because the host was named by a response. */
export async function downloadPublicFile(raw: string, maxBytes: number): Promise<Buffer> {
  let url = raw;
  for (let hop = 0; hop < 4; hop++) {
    const response = await outboundFetch(url, { signal: AbortSignal.timeout(60_000) });
    if (response.status >= 300 && response.status < 400 && response.headers.get("location")) {
      url = new URL(response.headers.get("location")!, url).toString();
      continue;
    }
    if (!response.ok) throw new Error(`Download failed with HTTP ${response.status}`);
    return readCapped(response, maxBytes);
  }
  throw new Error("Too many redirects");
}
