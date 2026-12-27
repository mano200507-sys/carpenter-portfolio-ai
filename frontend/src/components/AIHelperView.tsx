import { type FormEvent, useId, useState } from "react";
import { buildCallHref, buildWhatsAppHref } from "../api";
import type { CopyBundle } from "../i18n/copy";
import type { ChatMessage, UiState } from "../types";

interface AIHelperViewProps {
  messages: ChatMessage[];
  uiState: UiState;
  draftSummary: string;
  onChangeDraftSummary: (value: string) => void;
  errorMessage: string;
  onSendMessage: (content: string) => void;
  onRetry: () => void;
  whatsappNumber: string;
  phoneNumber: string;
  copy: CopyBundle;
}

export function AIHelperView({
  messages,
  uiState,
  draftSummary,
  onChangeDraftSummary,
  errorMessage,
  onSendMessage,
  onRetry,
  whatsappNumber,
  phoneNumber,
  copy,
}: AIHelperViewProps) {
  const [input, setInput] = useState("");
  const summaryId = useId();
  const chatInputId = useId();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || uiState === "in-progress") return;
    onSendMessage(trimmed);
    setInput("");
  }

  const summaryWhatsAppHref = buildWhatsAppHref(whatsappNumber, draftSummary);

  return (
    <section className="chat-box" aria-label={copy.tabAi}>
      <p className="ai-note">{copy.aiHelperNote}</p>

      <div className="bubble ai">{copy.aiGreeting}</div>

      {messages.map((msg, idx) => (
        <div key={`${msg.role}-${idx}`} className={`bubble ${msg.role === "user" ? "user" : "ai"}`}>
          {msg.content}
        </div>
      ))}

      {uiState === "in-progress" && (
        <div className="bubble ai" role="status" aria-live="polite">
          {copy.aiThinking}
        </div>
      )}

      {uiState === "error" && (
        <div className="state-panel error" role="alert">
          <h2>{copy.aiErrorTitle}</h2>
          <p>{errorMessage || copy.aiErrorBody}</p>
          <div className="cta-row" style={{ justifyContent: "center" }}>
            <button type="button" className="btn btn-call" onClick={onRetry}>
              {copy.retry}
            </button>
            <a
              className="btn btn-wa"
              href={buildWhatsAppHref(
                whatsappNumber,
                draftSummary || messages.filter((m) => m.role === "user").map((m) => m.content).join(" | ")
              )}
              target="_blank"
              rel="noopener noreferrer"
            >
              {copy.aiSendWhatsapp}
            </a>
            <a className="btn btn-call" href={buildCallHref(phoneNumber)}>
              {copy.callNow}
            </a>
          </div>
        </div>
      )}

      {uiState === "completed" && (
        <div className="summary-card">
          <h3>
            <label htmlFor={summaryId}>{copy.aiSummaryTitle}</label>
          </h3>
          <p>{copy.aiSummaryHelp}</p>
          <textarea
            id={summaryId}
            value={draftSummary}
            onChange={(e) => onChangeDraftSummary(e.target.value)}
          />
          <div className="cta-row">
            <a
              className="btn btn-wa"
              href={summaryWhatsAppHref}
              target="_blank"
              rel="noopener noreferrer"
            >
              {copy.aiSendWhatsapp}
            </a>
            <a className="btn btn-call" href={buildCallHref(phoneNumber)}>
              {copy.callNow}
            </a>
          </div>
        </div>
      )}

      {messages.length === 0 && uiState === "initial" && (
        <div className="quick-prompts">
          {copy.aiStarterPrompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              className="chip"
              onClick={() => onSendMessage(prompt)}
            >
              {prompt}
            </button>
          ))}
        </div>
      )}

      <form className="chat-form" onSubmit={handleSubmit}>
        <label htmlFor={chatInputId} className="visually-hidden">
          {copy.aiPlaceholder}
        </label>
        <input
          id={chatInputId}
          type="text"
          value={input}
          maxLength={800}
          onChange={(e) => setInput(e.target.value)}
          placeholder={copy.aiPlaceholder}
        />
        <button
          type="submit"
          className="btn btn-ai"
          disabled={uiState === "in-progress" || !input.trim()}
        >
          {copy.aiSend}
        </button>
      </form>
    </section>
  );
}
