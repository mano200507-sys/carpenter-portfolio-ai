import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

const mockConfig = {
  business_name: "Test Carpentry",
  service_area: "Test City",
  whatsapp_number: "919999999999",
  phone_number: "+919999999999",
  languages: ["en", "hi"],
  pricing_policy: "no_quotes",
};

const mockProjects = [
  {
    id: "proj-001",
    slug: "sample-teak-dining-table",
    category: "custom_furniture",
    title: "[Sample] 6-Seater Teak Dining Table",
    summary: "Placeholder custom furniture entry.",
    location_area: "Test City",
    completion_label: "Sample",
    cover_image_url: "/media/projects/proj-001-cover.svg",
    gallery_urls: ["/media/projects/proj-001-cover.svg"],
    featured: true,
  },
  {
    id: "proj-003",
    slug: "sample-door-hinge-repair",
    category: "repairs",
    title: "[Sample] Door Alignment & Hinge Restoration",
    summary: "Placeholder repair entry.",
    location_area: "Test City",
    completion_label: "Sample",
    cover_image_url: "/media/projects/proj-003-cover.svg",
    gallery_urls: ["/media/projects/proj-003-cover.svg"],
    featured: true,
  },
];

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("Carpenter Portfolio & AI Inquiry App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders landing portfolio and contact CTAs without blocking modal", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      if (url.includes("/api/portfolio")) {
        return jsonResponse({ items: mockProjects, total: mockProjects.length });
      }
      return jsonResponse({}, 404);
    });

    render(<App />);

    expect(await screen.findByText("[Sample] 6-Seater Teak Dining Table")).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /whatsapp/i }).length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByRole("link", { name: /call now/i }).length).toBeGreaterThanOrEqual(2);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("filters projects by category and opens detail view", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      if (url.includes("/api/portfolio/sample-door-hinge-repair")) {
        return jsonResponse(mockProjects[1]);
      }
      if (url.includes("category=repairs")) {
        return jsonResponse({ items: [mockProjects[1]], total: 1 });
      }
      return jsonResponse({ items: mockProjects, total: mockProjects.length });
    });

    render(<App />);
    await screen.findByText("[Sample] 6-Seater Teak Dining Table");

    await user.click(screen.getByRole("button", { name: "Repairs" }));
    expect(await screen.findByText("[Sample] Door Alignment & Hinge Restoration")).toBeInTheDocument();
    expect(screen.queryByText("[Sample] 6-Seater Teak Dining Table")).not.toBeInTheDocument();

    await user.click(screen.getByText("[Sample] Door Alignment & Hinge Restoration"));
    expect(await screen.findByRole("link", { name: /ask about similar work/i })).toBeInTheDocument();
  });

  it("shows empty state for empty category", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      if (url.includes("category=home_interiors")) {
        return jsonResponse({ items: [], total: 0 });
      }
      return jsonResponse({ items: mockProjects, total: mockProjects.length });
    });

    render(<App />);
    await screen.findByText("[Sample] 6-Seater Teak Dining Table");

    await user.click(screen.getByRole("button", { name: "Home Interiors" }));
    expect(await screen.findByText(/no projects in this category yet/i)).toBeInTheDocument();
  });

  it("toggles language without resetting selected category or view", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      if (url.includes("category=repairs")) {
        return jsonResponse({ items: [mockProjects[1]], total: 1 });
      }
      return jsonResponse({ items: mockProjects, total: mockProjects.length });
    });

    render(<App />);
    await screen.findByText("[Sample] 6-Seater Teak Dining Table");

    await user.click(screen.getByRole("button", { name: "Repairs" }));
    await user.click(screen.getByRole("button", { name: /switch language/i }));

    expect(await screen.findByRole("button", { name: "रिपेयर" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
  });

  it("renders error/offline state with direct WhatsApp and Call fallback on API failure", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      throw new TypeError("Failed to fetch");
    });

    render(<App />);

    expect(await screen.findByText(/could not load portfolio right now/i)).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /whatsapp/i }).length).toBeGreaterThanOrEqual(2);
  });

  it("shows in-progress indicator, allows editing summary, and updates WhatsApp href", async () => {
    const user = userEvent.setup();
    let resolveChat!: (value: Response) => void;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      if (url.includes("/api/portfolio")) {
        return jsonResponse({ items: mockProjects, total: mockProjects.length });
      }
      if (url.includes("/api/ai/chat")) {
        return new Promise<Response>((resolve) => {
          resolveChat = resolve;
        });
      }
      return jsonResponse({}, 404);
    });

    render(<App />);
    await screen.findByText("[Sample] 6-Seater Teak Dining Table");

    await user.click(screen.getByRole("button", { name: /ask ai helper/i }));
    await user.click(screen.getByRole("button", { name: "Custom 3-door wardrobe" }));

    expect(await screen.findByText(/preparing your reply/i)).toBeInTheDocument();

    resolveChat(
      jsonResponse({
        reply: "Summary ready!",
        status: "completed",
        handoff_ready: true,
        draft_summary: "Need 3-door wardrobe",
        whatsapp_url: "https://wa.me/919999999999?text=Need%203-door%20wardrobe",
        matched_projects: [],
      })
    );

    const textarea = await screen.findByLabelText(/review & edit before sending/i);
    await user.clear(textarea);
    await user.type(textarea, "Updated wardrobe note");

    await waitFor(() => {
      const waLink = screen.getByRole("link", { name: /send on whatsapp/i });
      expect(waLink.getAttribute("href")).toBe(
        `https://wa.me/919999999999?text=${encodeURIComponent("Updated wardrobe note")}`
      );
    });
  });

  it("renders project not-found state on 404", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      if (url.includes("/api/portfolio/sample-teak-dining-table")) {
        return jsonResponse({ detail: "Project not found" }, 404);
      }
      return jsonResponse({ items: mockProjects, total: mockProjects.length });
    });

    render(<App />);
    await screen.findByText("[Sample] 6-Seater Teak Dining Table");

    await user.click(screen.getByText("[Sample] 6-Seater Teak Dining Table"));
    expect(await screen.findByText(/project not found/i)).toBeInTheDocument();
  });

  it("shows AI error fallback with WhatsApp and Call when rate limited", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/site-config")) return jsonResponse(mockConfig);
      if (url.includes("/api/portfolio")) {
        return jsonResponse({ items: mockProjects, total: mockProjects.length });
      }
      if (url.includes("/api/ai/chat")) {
        return jsonResponse({ detail: "Too many requests" }, 429);
      }
      return jsonResponse({}, 404);
    });

    render(<App />);
    await screen.findByText("[Sample] 6-Seater Teak Dining Table");

    await user.click(screen.getByRole("button", { name: /ask ai helper/i }));
    await user.click(screen.getByRole("button", { name: "Custom 3-door wardrobe" }));

    expect(await screen.findByText(/ai helper is temporarily unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/too many messages/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /send on whatsapp/i })).toBeInTheDocument();
  });
});
