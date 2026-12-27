import type { CategoryFilter } from "../types";

export interface CopyBundle {
  brandSub: string;
  placeholderBanner: string;
  heroTitle: string;
  heroDesc: string;
  whatsapp: string;
  callNow: string;
  askAiCta: string;
  tabPortfolio: string;
  tabDetail: string;
  tabAi: string;
  categories: Record<CategoryFilter, string>;
  loadingPortfolio: string;
  emptyCategoryTitle: string;
  emptyCategoryBody: string;
  errorPortfolioTitle: string;
  errorPortfolioBody: string;
  retry: string;
  backToPortfolio: string;
  notFoundTitle: string;
  notFoundBody: string;
  detailErrorTitle: string;
  detailErrorBody: string;
  askSimilarWork: string;
  noDetailSelected: string;
  aiGreeting: string;
  aiHelperNote: string;
  aiPlaceholder: string;
  aiSend: string;
  aiThinking: string;
  aiSummaryTitle: string;
  aiSummaryHelp: string;
  aiSendWhatsapp: string;
  aiErrorTitle: string;
  aiErrorBody: string;
  aiRateLimitBody: string;
  aiStarterPrompts: string[];
  serviceDescriptions: Record<Exclude<CategoryFilter, "all">, string>;
  similarWorkMessage: (title: string) => string;
  switchLangLabel: string;
  completedBadge: string;
  placeholderAreaNote: string;
}

const enCopy: CopyBundle = {
  brandSub: "Custom Furniture · Interiors · Repairs",
  placeholderBanner:
    "Placeholder preview — final brand name, contact details, photos & pricing policy pending Gate 2 owner confirmation.",
  heroTitle: "Solid woodwork built for your home.",
  heroDesc:
    "Browse real projects below, then message or call directly — or let the AI helper prepare your inquiry in seconds.",
  whatsapp: "WhatsApp",
  callNow: "Call Now",
  askAiCta: "Ask AI Helper to Plan Your Inquiry",
  tabPortfolio: "Portfolio",
  tabDetail: "Project Detail",
  tabAi: "AI Helper",
  categories: {
    all: "All Work",
    custom_furniture: "Custom Furniture",
    home_interiors: "Home Interiors",
    repairs: "Repairs",
  },
  loadingPortfolio: "Loading portfolio projects…",
  emptyCategoryTitle: "No projects in this category yet",
  emptyCategoryBody:
    "Message us on WhatsApp or call to see recent photos directly from the workshop.",
  errorPortfolioTitle: "Could not load portfolio right now",
  errorPortfolioBody:
    "You appear to be offline or the server is unreachable. You can still contact the carpenter directly.",
  retry: "Try Again",
  backToPortfolio: "← Back to Portfolio",
  notFoundTitle: "Project not found",
  notFoundBody: "This work item is unavailable. Browse all projects or ask on WhatsApp.",
  detailErrorTitle: "Unable to load project details",
  detailErrorBody: "Please check your connection or call the carpenter directly.",
  askSimilarWork: "Ask About Similar Work",
  noDetailSelected: "Select any project from the Portfolio tab to view its details.",
  aiGreeting:
    "Namaste! I can help explain your carpentry need and prepare a clear summary for WhatsApp or a call. What work are you planning?",
  aiHelperNote:
    "No prices or dates are promised without the carpenter's review. You can edit your summary before sending.",
  aiPlaceholder: "Type your question or project need…",
  aiSend: "Send",
  aiThinking: "Preparing your reply…",
  aiSummaryTitle: "Review & Edit Before Sending",
  aiSummaryHelp: "Make any changes you like, then open WhatsApp or call directly.",
  aiSendWhatsapp: "Send on WhatsApp",
  aiErrorTitle: "AI helper is temporarily unavailable",
  aiErrorBody: "Your message is safe. Reach out directly on WhatsApp or call now.",
  aiRateLimitBody:
    "Too many messages in a short time. Please wait a moment or contact us directly on WhatsApp or Call.",
  aiStarterPrompts: [
    "Custom 3-door wardrobe",
    "Home interior woodwork",
    "Door or hinge repair",
  ],
  serviceDescriptions: {
    custom_furniture: "Tables, beds, cabinets, and made-to-order wood pieces.",
    home_interiors: "Wardrobes, modular kitchens, lofts, and full-room woodwork.",
    repairs: "Door alignment, hinges, locks, polish, and furniture restoration.",
  },
  similarWorkMessage: (title: string) =>
    `Hi, I saw "${title}" in your portfolio and would like to ask about similar work.`,
  switchLangLabel: "EN / हिंदी",
  completedBadge: "Portfolio ready — tap any project or contact directly.",
  placeholderAreaNote: "Service area",
};

const localCopy: CopyBundle = {
  brandSub: "कस्टम फर्नीचर · होम इंटीरियर · रिपेयर",
  placeholderBanner:
    "प्लेसहोल्डर प्रीव्यू — अंतिम नाम, संपर्क नंबर, असली फोटो और कीमत नीति मालिक की मंजूरी (Gate 2) के बाद जोड़ें।",
  heroTitle: "आपके घर के लिए मजबूत और भरोसेमंद वुडवर्क।",
  heroDesc:
    "नीचे हमारे काम देखें और सीधे WhatsApp या कॉल करें — या AI हेल्पर से अपनी जरूरत का सारांश तैयार कराएं।",
  whatsapp: "WhatsApp",
  callNow: "कॉल करें",
  askAiCta: "AI हेल्पर से अपना संदेश तैयार कराएं",
  tabPortfolio: "पोर्टफोलियो",
  tabDetail: "काम का विवरण",
  tabAi: "AI हेल्पर",
  categories: {
    all: "सभी काम",
    custom_furniture: "कस्टम फर्नीचर",
    home_interiors: "होम इंटीरियर",
    repairs: "रिपेयर",
  },
  loadingPortfolio: "पोर्टफोलियो लोड हो रहा है…",
  emptyCategoryTitle: "इस श्रेणी में अभी कोई प्रोजेक्ट नहीं है",
  emptyCategoryBody: "हाल के काम की फोटो देखने के लिए WhatsApp करें या सीधे कॉल करें।",
  errorPortfolioTitle: "अभी पोर्टफोलियो लोड नहीं हो सका",
  errorPortfolioBody: "इंटरनेट या सर्वर उपलब्ध नहीं है। आप सीधे कारपेंटर से संपर्क कर सकते हैं।",
  retry: "फिर से कोशिश करें",
  backToPortfolio: "← पोर्टफोलियो पर वापस जाएं",
  notFoundTitle: "प्रोजेक्ट नहीं मिला",
  notFoundBody: "यह प्रोजेक्ट उपलब्ध नहीं है। सभी प्रोजेक्ट देखें या WhatsApp पर पूछें।",
  detailErrorTitle: "विवरण लोड नहीं हो सका",
  detailErrorBody: "कृपया कनेक्शन जांचें या सीधे कॉल करें।",
  askSimilarWork: "ऐसे काम के बारे में पूछें",
  noDetailSelected: "विवरण देखने के लिए पोर्टफोलियो से कोई प्रोजेक्ट चुनें।",
  aiGreeting:
    "नमस्ते! मैं आपकी कारपेंटरी जरूरत समझने और WhatsApp या कॉल के लिए छोटा सारांश तैयार करने में मदद कर सकता हूँ। आप कौन सा काम कराना चाहते हैं?",
  aiHelperNote:
    "कारपेंटर की जांच के बिना कोई कीमत या पक्की तारीख नहीं दी जाती। भेजने से पहले आप सारांश बदल सकते हैं।",
  aiPlaceholder: "अपना सवाल या काम का विवरण लिखें…",
  aiSend: "भेजें",
  aiThinking: "जवाब तैयार हो रहा है…",
  aiSummaryTitle: "भेजने से पहले जांचें और बदलें",
  aiSummaryHelp: "जरूरत हो तो बदलाव करें, फिर WhatsApp पर भेजें या सीधे कॉल करें।",
  aiSendWhatsapp: "WhatsApp पर भेजें",
  aiErrorTitle: "AI हेल्पर अभी उपलब्ध नहीं है",
  aiErrorBody: "आपका संदेश सुरक्षित है। सीधे WhatsApp करें या कॉल करें।",
  aiRateLimitBody:
    "थोड़े समय में बहुत अधिक संदेश भेजे गए हैं। कृपया थोड़ा रुकें या सीधे WhatsApp/कॉल करें।",
  aiStarterPrompts: [
    "3-दरवाजे वाला वार्डरोब",
    "होम इंटीरियर वुडवर्क",
    "दरवाजा या कब्जे की रिपेयर",
  ],
  serviceDescriptions: {
    custom_furniture: "टेबल, बेड, कैबिनेट और ऑर्डर पर बने लकड़ी के फर्नीचर।",
    home_interiors: "वार्डरोब, मॉड्यूलर किचन, लॉफ्ट और कमरे का पूरा वुडवर्क।",
    repairs: "दरवाजे की सेटिंग, कब्जे, ताले, पॉलिश और फर्नीचर मरम्मत।",
  },
  similarWorkMessage: (title: string) =>
    `नमस्ते, मैंने आपके पोर्टफोलियो में "${title}" देखा और ऐसे काम के बारे में पूछना चाहता हूँ।`,
  switchLangLabel: "हिंदी / EN",
  completedBadge: "पोर्टफोलियो तैयार है — कोई भी काम देखें या सीधे संपर्क करें।",
  placeholderAreaNote: "सेवा क्षेत्र",
};

export function getCopy(lang: string): CopyBundle {
  return lang === "en" ? enCopy : localCopy;
}
