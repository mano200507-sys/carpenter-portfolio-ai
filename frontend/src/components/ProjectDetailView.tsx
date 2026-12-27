import { buildCallHref, buildWhatsAppHref } from "../api";
import type { CopyBundle } from "../i18n/copy";
import type { ProjectItem, UiState } from "../types";

interface ProjectDetailViewProps {
  project: ProjectItem | null;
  uiState: UiState;
  errorMessage: string;
  onBack: () => void;
  whatsappNumber: string;
  phoneNumber: string;
  copy: CopyBundle;
}

export function ProjectDetailView({
  project,
  uiState,
  errorMessage,
  onBack,
  whatsappNumber,
  phoneNumber,
  copy,
}: ProjectDetailViewProps) {
  if (uiState === "in-progress") {
    return <div className="skeleton" role="status" aria-label={copy.loadingPortfolio} />;
  }

  if (uiState === "empty" || (!project && uiState === "initial")) {
    return (
      <div className="state-panel" role="status">
        <h2>{copy.notFoundTitle}</h2>
        <p>{uiState === "empty" ? copy.notFoundBody : copy.noDetailSelected}</p>
        <div className="cta-row" style={{ justifyContent: "center" }}>
          <button type="button" className="btn btn-call" onClick={onBack}>
            {copy.backToPortfolio}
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
    );
  }

  if (uiState === "error") {
    return (
      <div className="state-panel error" role="alert">
        <h2>{copy.detailErrorTitle}</h2>
        <p>{errorMessage || copy.detailErrorBody}</p>
        <div className="cta-row" style={{ justifyContent: "center" }}>
          <button type="button" className="btn btn-call" onClick={onBack}>
            {copy.backToPortfolio}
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
    );
  }

  if (!project) return null;

  const waMessage = copy.similarWorkMessage(project.title);
  const gallery =
    project.gallery_urls && project.gallery_urls.length > 0
      ? project.gallery_urls
      : [project.cover_image_url];

  return (
    <article className="detail-card">
      <div className="detail-gallery">
        {gallery.map((url, idx) => (
          <img key={`${url}-${idx}`} src={url} alt={`${project.title} (${idx + 1})`} />
        ))}
      </div>
      <div className="detail-body">
        <button type="button" className="btn btn-call" onClick={onBack}>
          {copy.backToPortfolio}
        </button>
        <div style={{ marginTop: "12px" }}>
          <span className="badge">{copy.categories[project.category]}</span>
        </div>
        <h2>{project.title}</h2>
        <p>{project.summary}</p>
        <p className="meta-line">
          {[project.completion_label, project.location_area].filter(Boolean).join(" · ")}
        </p>
        <div className="cta-row">
          <a
            className="btn btn-wa"
            href={buildWhatsAppHref(whatsappNumber, waMessage)}
            target="_blank"
            rel="noopener noreferrer"
          >
            {copy.askSimilarWork}
          </a>
          <a className="btn btn-call" href={buildCallHref(phoneNumber)}>
            {copy.callNow}
          </a>
        </div>
      </div>
    </article>
  );
}
