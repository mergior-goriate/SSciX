import type { Metadata } from "next";
import { fetchScienceNews } from "./feed";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Notícias de Ciência" };

const formatDate = new Intl.DateTimeFormat("pt-MZ", { dateStyle: "long", timeZone: "Africa/Maputo" });

export default async function ScienceNews() {
  const news = process.env.SDS_SCIENCE_NEWS_ENABLED === "true" ? await fetchScienceNews() : null;
  return (
    <main className="site-width landing">
      <h1>Notícias de Ciência</h1>
      <p>Notícias publicadas no Sussurros do Saber.</p>
      {news === null ? <p>As notícias estão temporariamente indisponíveis.</p>
        : news.length === 0 ? <p>Ainda não há notícias publicadas em português.</p>
        : <ul>{news.map((item) => (
          <li key={item.public_id}>
            <article>
              <h2><a href={item.canonical_url}>{item.title}</a></h2>
              <p>{item.abstract}</p>
              <time dateTime={item.published_at}>{formatDate.format(new Date(item.published_at))}</time>
            </article>
          </li>
        ))}</ul>}
    </main>
  );
}
