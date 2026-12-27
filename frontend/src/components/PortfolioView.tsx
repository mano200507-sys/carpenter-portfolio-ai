import { buildCallHref, buildWhatsAppHref } from "../api";
import type { CopyBundle } from "../i18n/copy";
import type { CategoryFilter, ProjectItem, UiState } from "../types";

const CATEGORIES: CategoryFilter[] = ["all", "custom_furniture", "home_interiors", "repairs"];

interface PortfolioViewProps {
  category: CategoryFilter;
  onSelectCategory: (category: CategoryFilter) => void;
  projects: ProjectItem[];
  uiState: UiState;
  errorMessage: string;
  onRetry: () => void;
  onOpenProject: (slug: string) => void;
  whatsappNumber: string;
  phoneNumber: string;
  copy: CopyBundle;
}

export function PortfolioView({
  category,
  onSelectCategory,
  projects,
  uiState,
  errorMessage,
  onRetry,
  onOpenProject,
  whatsappNumber,
  phoneNumber,
  copy,
}: PortfolioViewProps) {
  return (
    <section aria-label={copy.tabPortfolio}>
      <div className="filters" role="group" aria-label="Portfolio categories">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            type="button"
            className={`chip ${category === cat ? "active" : ""}`}
            aria-pressed={category === cat}
            onClick={() => onSelectCategory(cat)}
          >
            {copy.categories[cat]}
          </button>
        ))}
      </div>

      {category === "all" && (
        <div className="services-strip" aria-label={copy.brandSub}>
          {(["custom_furniture", "home_interiors", "repairs"] as const).map((svc) => (
            <div key={svc} className="service-item">
              <strong>{copy.categories[svc]}</strong>
              <span>{copy.serviceDescriptions[svc]}</span>
            </div>
          ))}
        </div>
      )}

      {uiState === "in-progress" && (
        <div className="skeleton-grid" role="status" aria-label={copy.loadingPortfolio}>
          <div className="skeleton" />
          <div className="skeleton" />
          <div className="skeleton" />
        </div>
      )}

      {uiState === "empty" && (
        <div className="state-panel" role="status">
          <h2>{copy.emptyCategoryTitle}</h2>
          <p>{copy.emptyCategoryBody}</p>
          <div className="cta-row" style={{ justifyContent: "center" }}>
            <a
              className="btn btn-wa"
              href={buildWhatsAppHref(whatsappNumber)}
              target="_blank"
              rel="noopener noreferrer"
            >
              {copy.whatsapp}
            </a>
            <a className="btn btn-call" href={buildCallHref(phoneNumber)}>
              {copy.callNow}
            </a>
          </div>
        </div>
      )}

      {uiState === "error" && (
        <div className="state-panel error" role="alert">
          <h2>{copy.errorPortfolioTitle}</h2>
          <p>{errorMessage || copy.errorPortfolioBody}</p>
          <div className="cta-row" style={{ justifyContent: "center" }}>
            <button type="button" className="btn btn-call" onClick={onRetry}>
              {copy.retry}
            </button>
            <a
              className="btn btn-wa"
              href={buildWhatsAppHref(whatsappNumber)}
              target="_blank"
              rel="noopener noreferrer"
            >
              {copy.whatsapp}
            </a>
            <a className="btn btn-call" href={buildCallHref(phoneNumber)}>
              {copy.callNow}
            </a>
          </div>
        </div>
      )}

      {(uiState === "initial" || uiState === "completed") && projects.length > 0 && (
        <>
          <div className="portfolio-grid">
            {projects.map((project) => (
              <button
                key={project.id}
                type="button"
                className="project-card"
                onClick={() => onOpenProject(project.slug)}
              >
                <img src={project.cover_image_url} alt={project.title} loading="lazy" />
                <div className="card-body">
                  <span className="badge">{copy.categories[project.category]}</span>
                  <h2>{project.title}</h2>
                  <p>{project.summary}</p>
                </div>
              </button>
            ))}
          </div>
          {uiState === "completed" && <p className="status-note">{copy.completedBadge}</p>}
        </>
      )}
    </section>
  );
}
