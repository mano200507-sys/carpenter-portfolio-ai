import type { CopyBundle } from "../i18n/copy";

interface HeaderProps {
  businessName: string;
  serviceArea: string;
  copy: CopyBundle;
  onToggleLanguage: () => void;
}

export function Header({ businessName, serviceArea, copy, onToggleLanguage }: HeaderProps) {
  return (
    <header className="site-header">
      <div className="brand">
        <span className="brand-name">{businessName}</span>
        <span className="brand-sub">
          {copy.brandSub} · {serviceArea}
        </span>
      </div>
      <button
        type="button"
        className="lang-toggle"
        onClick={onToggleLanguage}
        aria-label="Switch language"
      >
        {copy.switchLangLabel}
      </button>
    </header>
  );
}
