const endpoint = "https://www.sussurrosdosaber.com/api/v1/news?lang=pt&per_page=5&sort=newest";

type News = {
  public_id: string;
  title: string;
  abstract: string;
  published_at: string;
  canonical_url: string;
};

function publicNews(value: unknown): value is News {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string, unknown>;
  return row.language === "pt" && row.type === "news"
    && typeof row.public_id === "string" && /^[a-f0-9-]{36}$/.test(row.public_id)
    && typeof row.title === "string" && row.title.length <= 300
    && typeof row.abstract === "string" && row.abstract.length <= 2000
    && typeof row.published_at === "string" && Number.isFinite(Date.parse(row.published_at))
    && typeof row.canonical_url === "string"
    && /^https:\/\/www\.sussurrosdosaber\.com\/noticias\/[a-z0-9-]+$/.test(row.canonical_url);
}

export async function fetchScienceNews(fetcher: typeof fetch = fetch): Promise<News[] | null> {
  try {
    const response = await fetcher(endpoint, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(3500),
      headers: { Accept: "application/json" },
    });
    if (!response.ok) return null;
    const payload = await response.json();
    if (payload?.success !== true || !Array.isArray(payload.data) || payload.data.length > 5) return null;
    return payload.data.every(publicNews) ? payload.data : null;
  } catch {
    return null;
  }
}
