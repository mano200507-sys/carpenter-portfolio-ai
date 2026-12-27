---
name: ux-rules
description: Apply when designing or building customer-facing screens, portfolio browsing, bilingual toggles, the AI inquiry helper, and WhatsApp/call handoff flows.
---

- **Mobile-first reachability**: Design for 360px–430px phones first, then scale cleanly to desktop. Primary actions (WhatsApp, Call, Ask AI) must stay easy to tap (min 44x44px touch targets) and never require horizontal scrolling.
- **Fast contact path**: A customer must be able to reach WhatsApp or a direct phone call in **1–2 taps** from the home page, any portfolio item, and the end of an AI conversation.
- **Portfolio before chat**: Past work photos, categories (custom furniture, home interiors, repairs), and trust details must be immediately visible on landing — never buried behind a mandatory chat modal or login wall.
- **Every state handled explicitly**: Every data-driven or interactive view (portfolio grid, item detail, AI helper) must cover `initial`, `in-progress` (loading/typing), `completed` (summary ready), `empty/not-found`, and `error/offline` (with a direct WhatsApp/call fallback when AI or network fails).
- **Clear bilingual UX**: Switching between English and the confirmed regional language must be visible in one tap and preserve the customer's current screen/context.
- **Transparent AI handoff**: The AI must clearly show the drafted inquiry summary for the customer to review/edit before opening WhatsApp or initiating a call — never silently send messages or promise unconfirmed prices/dates.
- **Honest trust cues**: Use only real project photos, descriptions, and reviews supplied by the `<OWNER>`. When content is missing, show an honest empty state or placeholder clearly flagged for Gate 2 rather than fabricated testimonials.
