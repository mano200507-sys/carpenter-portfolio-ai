import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  buildCallHref,
  buildWhatsAppHref,
  getPortfolio,
  getProjectBySlug,
  getSiteConfig,
  sendAiChat,
} from "./api";
import { AIHelperView } from "./components/AIHelperView";
import { Header } from "./components/Header";
import { PortfolioView } from "./components/PortfolioView";
import { ProjectDetailView } from "./components/ProjectDetailView";
import { StickyContactBar } from "./components/StickyContactBar";
import { getCopy } from "./i18n/copy";
import type {
  CategoryFilter,
  ChatMessage,
  ProjectItem,
  SiteConfig,
  UiState,
  ViewMode,
} from "./types";

const DEFAULT_CONFIG: SiteConfig = {
  business_name: "Placeholder Carpentry",
  service_area: "Service Area Pending",
  whatsapp_number: "910000000000",
  phone_number: "+910000000000",
  languages: ["en", "hi"],
  pricing_policy: "no_quotes",
};

function createSessionId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `sess-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export default function App() {
  const [config, setConfig] = useState<SiteConfig>(DEFAULT_CONFIG);
  const [lang, setLang] = useState<string>("en");
  const [view, setView] = useState<ViewMode>("portfolio");
  const [category, setCategory] = useState<CategoryFilter>("all");

  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [portfolioState, setPortfolioState] = useState<UiState>("in-progress");
  const [portfolioError, setPortfolioError] = useState("");

  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [selectedProject, setSelectedProject] = useState<ProjectItem | null>(null);
  const [detailState, setDetailState] = useState<UiState>("initial");
  const [detailError, setDetailError] = useState("");

  const sessionIdRef = useRef<string>(createSessionId());
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [aiState, setAiState] = useState<UiState>("initial");
  const [aiError, setAiError] = useState("");
  const [draftSummary, setDraftSummary] = useState("");

  const copy = getCopy(lang);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    let active = true;
    getSiteConfig()
      .then((cfg) => {
        if (active) setConfig(cfg);
      })
      .catch(() => {
        // Keep safe defaults so contact fallback remains usable
      });
    return () => {
      active = false;
    };
  }, []);

  const loadPortfolio = useCallback(async (cat: CategoryFilter, currentLang: string) => {
    setPortfolioState("in-progress");
    setPortfolioError("");
    try {
      const data = await getPortfolio(cat, currentLang);
      setProjects(data.items);
      setPortfolioState(data.items.length === 0 ? "empty" : "completed");
    } catch (err) {
      setProjects([]);
      setPortfolioState("error");
      setPortfolioError(err instanceof Error ? err.message : copy.errorPortfolioBody);
    }
  }, [copy.errorPortfolioBody]);

  useEffect(() => {
    void loadPortfolio(category, lang);
  }, [category, lang, loadPortfolio]);

  const loadProject = useCallback(async (slug: string, currentLang: string) => {
    setDetailState("in-progress");
    setDetailError("");
    try {
      const item = await getProjectBySlug(slug, currentLang);
      setSelectedProject(item);
      setDetailState("completed");
    } catch (err) {
      setSelectedProject(null);
      if (err instanceof ApiError && err.status === 404) {
        setDetailState("empty");
      } else {
        setDetailState("error");
        setDetailError(err instanceof Error ? err.message : copy.detailErrorBody);
      }
    }
  }, [copy.detailErrorBody]);

  useEffect(() => {
    if (selectedSlug) {
      void loadProject(selectedSlug, lang);
    }
  }, [selectedSlug, lang, loadProject]);

  function handleToggleLanguage() {
    const regional = config.languages.find((code) => code !== "en") ?? "hi";
    setLang((prev) => (prev === "en" ? regional : "en"));
  }

  function handleOpenProject(slug: string) {
    setSelectedSlug(slug);
    setView("detail");
  }

  async function runChat(nextMessages: ChatMessage[]) {
    setAiState("in-progress");
    setAiError("");
    try {
      const reply = await sendAiChat(sessionIdRef.current, lang, nextMessages);
      setMessages([...nextMessages, { role: "assistant", content: reply.reply }]);
      if (reply.handoff_ready && reply.draft_summary) {
        setDraftSummary((prev) => prev || reply.draft_summary || "");
        setAiState("completed");
      } else {
        setAiState("initial");
      }
    } catch (err) {
      setAiState("error");
      if (err instanceof ApiError && err.status === 429) {
        setAiError(copy.aiRateLimitBody);
      } else {
        setAiError(copy.aiErrorBody);
      }
    }
  }

  function handleSendMessage(content: string) {
    const nextMessages: ChatMessage[] = [...messages, { role: "user", content }];
    setMessages(nextMessages);
    void runChat(nextMessages);
  }

  return (
    <div className="app-shell">
      <div className="placeholder-banner">{copy.placeholderBanner}</div>

      <Header
        businessName={config.business_name}
        serviceArea={config.service_area}
        copy={copy}
        onToggleLanguage={handleToggleLanguage}
      />

      <section className="hero">
        <h1>{copy.heroTitle}</h1>
        <p>{copy.heroDesc}</p>
        <div className="cta-row">
          <a
            className="btn btn-wa"
            href={buildWhatsAppHref(config.whatsapp_number)}
            target="_blank"
            rel="noopener noreferrer"
          >
            {copy.whatsapp}
          </a>
          <a className="btn btn-call" href={buildCallHref(config.phone_number)}>
            {copy.callNow}
          </a>
          <button type="button" className="btn btn-ai" onClick={() => setView("ai")}>
            {copy.askAiCta}
          </button>
        </div>
      </section>

      <nav className="view-tabs" aria-label="Primary views">
        <button
          type="button"
          className={`tab-btn ${view === "portfolio" ? "active" : ""}`}
          onClick={() => setView("portfolio")}
        >
          {copy.tabPortfolio}
        </button>
        <button
          type="button"
          className={`tab-btn ${view === "detail" ? "active" : ""}`}
          onClick={() => setView("detail")}
        >
          {copy.tabDetail}
        </button>
        <button
          type="button"
          className={`tab-btn ${view === "ai" ? "active" : ""}`}
          onClick={() => setView("ai")}
        >
          {copy.tabAi}
        </button>
      </nav>

      <main className="main-content">
        {view === "portfolio" && (
          <PortfolioView
            category={category}
            onSelectCategory={setCategory}
            projects={projects}
            uiState={portfolioState}
            errorMessage={portfolioError}
            onRetry={() => void loadPortfolio(category, lang)}
            onOpenProject={handleOpenProject}
            whatsappNumber={config.whatsapp_number}
            phoneNumber={config.phone_number}
            copy={copy}
          />
        )}

        {view === "detail" && (
          <ProjectDetailView
            project={selectedProject}
            uiState={detailState}
            errorMessage={detailError}
            onBack={() => setView("portfolio")}
            whatsappNumber={config.whatsapp_number}
            phoneNumber={config.phone_number}
            copy={copy}
          />
        )}

        {view === "ai" && (
          <AIHelperView
            messages={messages}
            uiState={aiState}
            draftSummary={draftSummary}
            onChangeDraftSummary={setDraftSummary}
            errorMessage={aiError}
            onSendMessage={handleSendMessage}
            onRetry={() => void runChat(messages)}
            whatsappNumber={config.whatsapp_number}
            phoneNumber={config.phone_number}
            copy={copy}
          />
        )}
      </main>

      <StickyContactBar
        whatsappNumber={config.whatsapp_number}
        phoneNumber={config.phone_number}
        copy={copy}
      />
    </div>
  );
}
