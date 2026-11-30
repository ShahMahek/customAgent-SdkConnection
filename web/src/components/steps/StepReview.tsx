"use client";

import type { BriefOptions, Client, Meeting } from "@/lib/types";
import { OPTION_LABELS } from "./StepOptions";

export function StepReview({ client, meeting, options }: { client: Client; meeting: Meeting; options: BriefOptions }) {
  return (
    <div className="review-card">
      <div className="review-row">
        <span className="review-label">Client</span>
        <span>
          <strong>{client.name}</strong> <span className="muted">· {client.accountId}</span>
          <br />
          <span className="muted small">Tier {client.tier} · {client.channel} · owner {client.owner}</span>
        </span>
      </div>
      <div className="review-row">
        <span className="review-label">Meeting</span>
        <span>
          <strong>{meeting.subject}</strong>
          <br />
          <span className="muted small">{meeting.display}</span>
        </span>
      </div>
      <div className="review-row">
        <span className="review-label">Include</span>
        <span className="chips">
          <span className="pill blue">Meeting details</span>
          {OPTION_LABELS.map(({ key, title }) => (
            <span key={key} className={`pill ${options[key] ? "blue" : "off"}`}>{title}</span>
          ))}
        </span>
      </div>
      <p className="muted small no-margin">
        The Copilot Studio agent reads the Atlas SharePoint lists as you, so the brief only uses data you can access.
      </p>
    </div>
  );
}
