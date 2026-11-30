"use client";

import * as AC from "adaptivecards";
import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";

// Minimal, safe markdown for TextBlocks: escapes HTML, then supports "- " bullets and **bold**.
// Discount status phrases are highlighted so pending approvals stand out.
AC.AdaptiveCard.onProcessMarkdown = (text, result) => {
  const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const inline = (s: string) =>
    esc(s)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      // (?:&amp;|[^;]) lets "&" (already escaped to &amp;) stay inside the highlighted phrase
      .replace(/(\d+% discount waiting for approval(?: from|:) (?:&amp;|[^;])+)/, '<span class="flag amber">$1</span>')
      .replace(/(\d+% discount approved(?: by (?:&amp;|[^;(])*[^;( ])?(?: \([^)]*\))?)/, '<span class="flag green">$1</span>');
  const lines = text.split("\n").filter((l) => l.trim() !== "");
  if (lines.length && lines.every((l) => l.startsWith("- "))) {
    result.outputHtml = `<ul>${lines.map((l) => `<li>${inline(l.slice(2))}</li>`).join("")}</ul>`;
  } else {
    result.outputHtml = lines.map((l) => `<p>${inline(l)}</p>`).join("");
  }
  result.didProcess = true;
};

const hostConfig = new AC.HostConfig({
  fontFamily: "inherit",
  spacing: { small: 4, default: 8, medium: 16, large: 22, extraLarge: 32, padding: 0 },
  separator: { lineThickness: 1, lineColor: "#e3e6ec" },
  fontSizes: { small: 12, default: 14, medium: 16, large: 20, extraLarge: 24 },
  containerStyles: {
    default: {
      backgroundColor: "#ffffff",
      foregroundColors: {
        default: { default: "#1f2430", subtle: "#5b6475" },
        accent: { default: "#2459d6", subtle: "#2459d6" },
        good: { default: "#1d7a46", subtle: "#1d7a46" },
        warning: { default: "#a45a00", subtle: "#a45a00" },
        attention: { default: "#b42318", subtle: "#b42318" },
      },
    },
  },
  factSet: {
    title: { weight: "Bolder", color: "Default", size: "Default", isSubtle: true, wrap: true, maxWidth: 150 },
    value: { color: "Default", size: "Default", wrap: true },
    spacing: 8,
  },
});

export interface BriefCardHandle {
  text: () => string;
}

interface Props {
  card: Record<string, unknown>;
  /** Called with the button's data when the user clicks a card button (Action.Submit), e.g. "Allow". */
  onSubmit?: (data: Record<string, unknown>) => void;
  className?: string;
}

export const BriefCard = forwardRef<BriefCardHandle, Props>(function BriefCard({ card, onSubmit, className }, ref) {
  const host = useRef<HTMLDivElement>(null);
  const submitRef = useRef(onSubmit);
  useEffect(() => {
    submitRef.current = onSubmit;
  }, [onSubmit]);

  useImperativeHandle(ref, () => ({ text: () => host.current?.innerText ?? "" }));

  useEffect(() => {
    const el = host.current;
    if (!el) return;
    el.innerHTML = "";
    try {
      const ac = new AC.AdaptiveCard();
      ac.hostConfig = hostConfig;
      ac.onExecuteAction = (action) => {
        if (action instanceof AC.SubmitAction && submitRef.current) {
          submitRef.current((action.data ?? {}) as Record<string, unknown>);
        }
      };
      ac.parse(card);
      const rendered = ac.render();
      if (rendered) el.appendChild(rendered);
    } catch {
      el.textContent = "The brief could not be displayed.";
    }
  }, [card]);

  return <div className={className ?? "brief-card"} ref={host} />;
});
