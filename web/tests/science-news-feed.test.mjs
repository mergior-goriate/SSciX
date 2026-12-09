import { test } from "node:test";
import assert from "node:assert/strict";
import { fetchScienceNews } from "../app/noticias-ciencia/feed.ts";

const article = {
  public_id: "5f4e3d2c-1b0a-4c5e-9f00-0123456789ab",
  type: "news",
  title: "Notícia publicada",
  abstract: "Resumo da notícia",
  published_at: "2026-12-09T10:00:00Z",
  language: "pt",
  canonical_url: "https://www.sussurrosdosaber.com/noticias/publicacao",
};
const respond = (data) => Response.json({ success: true, data });

test("refreshes Portuguese results, corrections and removals", async () => {
  let items = [article];
  const feed = async (url, options) => {
    assert.equal(new URL(url).searchParams.get("lang"), "pt");
    assert.equal(new URL(url).searchParams.get("per_page"), "5");
    assert.equal(options.cache, "no-store");
    assert.equal(options.redirect, "error");
    assert.equal(options.credentials, undefined);
    return respond(items);
  };
  assert.deepEqual(await fetchScienceNews(feed), [article]);
  items = [{ ...article, title: "Título corrigido" }];
  assert.equal((await fetchScienceNews(feed))[0].title, "Título corrigido");
  items = [];
  assert.deepEqual(await fetchScienceNews(feed), []);
});

test("separates service errors from an empty feed and filters malformed contracts", async () => {
  assert.equal(await fetchScienceNews(async () => new Response(null, { status: 503 })), null);
  assert.equal(await fetchScienceNews(async () => respond([{ ...article, language: "en" }])), null);
  assert.equal(await fetchScienceNews(async () => respond([{ ...article, canonical_url: "https://example.org/news" }])), null);
  assert.equal(await fetchScienceNews(async () => { throw new Error("offline"); }), null);
});
