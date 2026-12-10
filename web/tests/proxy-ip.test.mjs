import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import test from "node:test";
import { GET } from "../app/api/v1/[...path]/route.ts";

test("assina apenas o IP singular recebido pelo cabeçalho configurado", async (t) => {
  const secret = "local-test-secret-not-for-deployment";
  t.mock.method(globalThis, "fetch", async (_url, { headers }) => {
    const ip = headers.get("x-sscix-client-ip");
    const proof = headers.get("x-sscix-proxy-proof");
    if (ip) {
      const [timestamp, signature] = proof.split(".");
      assert.equal(signature, createHmac("sha256", secret).update(`${timestamp}.${ip}`).digest("hex"));
    }
    assert.equal(headers.has("x-forwarded-for"), false);
    return Response.json({ ip, proof });
  });

  process.env.SSCIX_PROXY_SECRET = secret;
  process.env.SSCIX_INGRESS_IP_HEADER = "x-test-ingress-ip";
  try {
    for (const [address, expected] of [
      ["192.0.2.10", "192.0.2.10"],
      ["2001:db8::1", "2001:db8::1"],
      ["192.0.2.10, 192.0.2.11", null],
      [null, null],
    ]) {
      const headers = new Headers({
        "x-forwarded-for": "192.0.2.99",
        "x-sscix-client-ip": "192.0.2.99",
        "x-sscix-proxy-proof": "externa",
      });
      if (address) headers.set("x-test-ingress-ip", address);
      const response = await GET({
        headers, method: "GET", nextUrl: new URL("http://localhost/api/v1/health"),
      }, { params: Promise.resolve({ path: ["health"] }) });
      assert.equal(response.status, 200);
      const { ip, proof } = await response.json();
      assert.equal(ip, expected);
      assert.equal(Boolean(proof), Boolean(expected));
    }
  } finally {
    delete process.env.SSCIX_PROXY_SECRET;
    delete process.env.SSCIX_INGRESS_IP_HEADER;
  }
});
