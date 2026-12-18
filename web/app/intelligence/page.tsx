import { BrainCircuit, Lightbulb, UsersRound } from "lucide-react";
import Link from "next/link";
import Avatar from "../avatar";
import NeuroMatchFeedback from "./neuromatch-feedback";
import { fetchMemberApi } from "../../member-api";

export const metadata = { title: "Inteligência científica | SSciX" };

type Recommendation = {
  slug: string;
  name: string;
  institution: string;
  specialization: string;
  photo: string;
  score: number;
  matched_topics: string[];
  reasons: string[];
};

export default async function IntelligencePage() {
  const response = await fetchMemberApi("/api/v1/intelligence/neuromatch/recommendations?limit=12")
    .catch(() => null);
  const authenticated = response?.status !== 401;
  const available = Boolean(response?.ok);
  const recommendations: Recommendation[] = available ? await response!.json() : [];

  return (
    <main className="site-width information-shell">
      <header className="information-hero">
        <div>
          <h1>Inteligência científica</h1>
          <p>Descubra investigadores com interesses científicos próximos ou complementares.</p>
        </div>
        <span className="information-hero-icon"><BrainCircuit size={32} aria-hidden="true" /></span>
      </header>

      <div className="neuromatch-content">
        <section className="panel neuromatch-intro">
          <h2><UsersRound size={21} aria-hidden="true" /> NeuroMatch</h2>
          <p>As recomendações são calculadas a partir das palavras-chave, da especialização e dos interesses declarados nos perfis públicos. Cada resultado apresenta os pontos de correspondência que contribuíram para a classificação.</p>
          <p className="muted"><small>A pontuação indica semelhança textual e não representa uma probabilidade de colaboração ou uma avaliação da qualidade científica.</small></p>
        </section>

        {!authenticated ? (
          <section className="panel information-card">
            <h2>Entre para consultar as recomendações</h2>
            <p>O NeuroMatch utiliza as áreas de investigação e os interesses do seu perfil para encontrar investigadores relevantes.</p>
            <Link className="primary" href="/entrar">Iniciar sessão</Link>
          </section>
        ) : !available ? (
          <p className="notice error" role="status">Não foi possível carregar as recomendações neste momento. Tente novamente mais tarde.</p>
        ) : recommendations.length === 0 ? (
          <section className="panel information-card">
            <h2><Lightbulb size={21} aria-hidden="true" /> Complete o seu perfil científico</h2>
            <p>Ainda não existem correspondências suficientes. Acrescente palavras-chave, uma especialização e interesses científicos ao seu perfil para melhorar as recomendações.</p>
            <Link className="primary" href="/perfil">Actualizar o meu perfil</Link>
          </section>
        ) : (
          <section aria-label="Investigadores recomendados">
            <div className="neuromatch-grid">
              {recommendations.map((item) => (
                <article className="panel neuromatch-card" key={item.slug}>
                  <div className="neuromatch-identity">
                    <Avatar name={item.name} photo={item.photo} />
                    <div>
                      <strong><Link href={`/u/${item.slug}`}>{item.name}</Link></strong>
                      {item.specialization && <p>{item.specialization}</p>}
                      {item.institution && <p>{item.institution}</p>}
                    </div>
                  </div>
                  <div>
                    <div className="neuromatch-score">
                      <span>Correspondência textual</span>
                      <strong>{item.score.toFixed(1)}%</strong>
                    </div>
                    <div className="neuromatch-meter" role="meter" aria-label="Pontuação de correspondência"
                      aria-valuemin={0} aria-valuemax={100} aria-valuenow={item.score}>
                      <span style={{ width: `${Math.max(0, Math.min(100, item.score))}%` }} />
                    </div>
                  </div>
                  {item.matched_topics.length > 0 && (
                    <ul className="neuromatch-topics" aria-label="Temas coincidentes">
                      {item.matched_topics.map((topic) => <li key={topic}>{topic}</li>)}
                    </ul>
                  )}
                  <ul className="neuromatch-reasons">
                    {item.reasons.map((reason) => <li key={reason}>{reason}</li>)}
                  </ul>
                  <Link className="primary" href={`/u/${item.slug}`}>Ver perfil</Link>
                  <NeuroMatchFeedback slug={item.slug} />
                </article>
              ))}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}
