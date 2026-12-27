import { buildCallHref, buildWhatsAppHref } from "../api";
import type { CopyBundle } from "../i18n/copy";

interface StickyContactBarProps {
  whatsappNumber: string;
  phoneNumber: string;
  copy: CopyBundle;
}

export function StickyContactBar({ whatsappNumber, phoneNumber, copy }: StickyContactBarProps) {
  return (
    <footer className="sticky-cta" aria-label="Direct contact actions">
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
    </footer>
  );
}
