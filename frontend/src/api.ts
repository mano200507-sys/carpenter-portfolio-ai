import type {
  CategoryFilter,
  ChatMessage,
  ChatResponse,
  PortfolioResponse,
  ProjectItem,
  SiteConfig,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch {
    throw new ApiError("Network error or offline", 0);
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string };
      if (data.detail) detail = data.detail;
    } catch {
      // Keep default error message
    }
    throw new ApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

export function getSiteConfig(): Promise<SiteConfig> {
  return fetchJson<SiteConfig>("/api/site-config");
}

export function getPortfolio(category: CategoryFilter, lang: string): Promise<PortfolioResponse> {
  const params = new URLSearchParams({ category, lang });
  return fetchJson<PortfolioResponse>(`/api/portfolio?${params.toString()}`);
}

export function getProjectBySlug(slug: string, lang: string): Promise<ProjectItem> {
  const params = new URLSearchParams({ lang });
  return fetchJson<ProjectItem>(`/api/portfolio/${encodeURIComponent(slug)}?${params.toString()}`);
}

export function sendAiChat(
  sessionId: string,
  language: string,
  messages: ChatMessage[]
): Promise<ChatResponse> {
  return fetchJson<ChatResponse>("/api/ai/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: sessionId,
      language,
      messages,
    }),
  });
}

export function buildWhatsAppHref(number: string, text?: string): string {
  const digits = number.replace(/\D/g, "");
  const query = text ? `?text=${encodeURIComponent(text)}` : "";
  return digits ? `https://wa.me/${digits}${query}` : `https://wa.me/${query}`;
}

export function buildCallHref(phoneNumber: string): string {
  const cleaned = phoneNumber.replace(/[^\d+]/g, "");
  return `tel:${cleaned}`;
}
