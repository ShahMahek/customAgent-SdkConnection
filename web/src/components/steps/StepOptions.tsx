"use client";

import type { BriefOptions } from "@/lib/types";
import { IconBag, IconBox, IconBuilding, IconCase, IconChart, IconDeal } from "../Icons";

export const OPTION_LABELS: { key: keyof BriefOptions; title: string; text: string; Icon: typeof IconDeal }[] = [
  { key: "accountSnapshot", title: "Account snapshot", text: "Tier, channel, owner and rating", Icon: IconBuilding },
  { key: "dealsAndDiscounts", title: "Deals and discounts", text: "This meeting's deal, other open deals and pending discounts", Icon: IconDeal },
  { key: "openCases", title: "Open cases", text: "Customer service cases that are not closed", Icon: IconCase },
  { key: "materialsToBring", title: "Materials to bring", text: "Approved line sheets and decks for this deal's division", Icon: IconBag },
  { key: "scorecard", title: "Retailer scorecard", text: "Latest on-time, fill-rate and chargeback figures", Icon: IconChart },
  { key: "backorders", title: "Backorders", text: "Order lines currently on backorder", Icon: IconBox },
];

export function StepOptions({ value, onChange }: { value: BriefOptions; onChange: (o: BriefOptions) => void }) {
  const all = OPTION_LABELS.every((o) => value[o.key]);
  const setAll = (on: boolean) =>
    onChange(Object.fromEntries(OPTION_LABELS.map((o) => [o.key, on])) as unknown as BriefOptions);

  return (
    <div className="stack">
      <div className="row between">
        <p className="muted small no-margin">The meeting details are always included.</p>
        <div className="row">
          <button type="button" className="btn ghost small-btn" onClick={() => setAll(true)} disabled={all}>Select all</button>
          <button type="button" className="btn ghost small-btn" onClick={() => setAll(false)}>Clear</button>
        </div>
      </div>
      <div className="option-grid">
        {OPTION_LABELS.map(({ key, title, text, Icon }) => (
          <label key={key} className={`option ${value[key] ? "selected" : ""}`}>
            <input type="checkbox" checked={value[key]} onChange={(e) => onChange({ ...value, [key]: e.target.checked })} />
            <span className="option-icon"><Icon size={20} /></span>
            <span className="option-main">
              <span className="option-title">{title}</span>
              <span className="option-text">{text}</span>
            </span>
            <span className="switch" aria-hidden />
          </label>
        ))}
      </div>
    </div>
  );
}
