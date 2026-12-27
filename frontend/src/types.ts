export type Category = "custom_furniture" | "home_interiors" | "repairs";
export type CategoryFilter = "all" | Category;
export type ViewMode = "portfolio" | "detail" | "ai";
export type UiState = "initial" | "in-progress" | "completed" | "empty" | "error";

export interface SiteConfig {
  business_name: string;
  service_area: string;
  whatsapp_number: string;
  phone_number: string;
  languages: string[];
  pricing_policy: string;
}

export interface ProjectItem {
  id: string;
  slug: string;
  category: Category;
  title: string;
  summary: string;
  location_area: string | null;
  completion_label: string | null;
  cover_image_url: string;
  gallery_urls: string[];
  featured: boolean;
}

export interface PortfolioResponse {
  items: ProjectItem[];
  total: intOrNumber;
}

type intOrNumber = number;

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatResponse {
  reply: string;
  status: "qualifying" | "completed";
  handoff_ready: boolean;
  draft_summary: string | null;
  whatsapp_url: string | null;
  matched_projects: string[];
}
