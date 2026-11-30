"use client";

import { useMemo, useState } from "react";
import type { Client, Meeting } from "@/lib/types";
import { IconSearch } from "../Icons";

interface Props {
  clients: Client[];
  accountId: string | null;
  meetingId: string | null;
  onClient: (accountId: string) => void;
  onMeeting: (meetingId: string) => void;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** Day and month from the meeting's own start text (no time-zone shifting). */
function dateParts(m: Meeting) {
  const [y, mo, d] = m.start.slice(0, 10).split("-").map(Number);
  return y && mo && d ? { day: String(d), month: MONTHS[mo - 1] } : null;
}

/** "20 Oct 2026, 14:00–15:00 (America/New_York)" -> "14:00–15:00 (America/New_York)" */
function timePart(display: string) {
  const i = display.indexOf(", ");
  return i > 0 ? display.slice(i + 2) : display;
}

export function StepClientMeeting({ clients, accountId, meetingId, onClient, onMeeting }: Props) {
  const [query, setQuery] = useState("");
  const client = clients.find((c) => c.accountId === accountId) ?? null;

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? clients.filter((c) => c.name.toLowerCase().includes(q) || c.accountId.toLowerCase().includes(q)) : clients;
  }, [clients, query]);

  // Upcoming meetings first (soonest first), then past ones.
  const meetings = client
    ? [...client.meetings].sort((a, b) => Number(a.isPast) - Number(b.isPast) || a.start.localeCompare(b.start))
    : [];

  return (
    <div className="cm-grid">
      <section className="cm-col" aria-labelledby="client-label">
        <div className="cm-head">
          <h3 id="client-label">Client</h3>
          <span className="muted small">{clients.length} with meetings</span>
        </div>
        <label className="search">
          <IconSearch size={16} />
          <input
            type="search"
            placeholder="Search by name or ID"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Search clients"
          />
        </label>
        <div className="client-list" role="radiogroup" aria-labelledby="client-label">
          {shown.map((c) => {
            const upcoming = c.meetings.filter((m) => !m.isPast).length;
            const selected = c.accountId === accountId;
            return (
              <label key={c.accountId} className={`client ${selected ? "selected" : ""}`}>
                <input type="radio" name="client" checked={selected} onChange={() => onClient(c.accountId)} />
                <span className="avatar" aria-hidden>{c.name.slice(0, 1)}</span>
                <span className="client-main">
                  <span className="client-name">{c.name}</span>
                  <span className="client-meta">{c.accountId} · Tier {c.tier} · {c.channel}</span>
                </span>
                <span className={`count ${upcoming ? "" : "none"}`}>
                  {upcoming ? `${upcoming} upcoming` : "past only"}
                </span>
              </label>
            );
          })}
          {!shown.length && <p className="muted empty">No client matches “{query}”.</p>}
        </div>
      </section>

      <section className="cm-col" aria-labelledby="meeting-label">
        <div className="cm-head">
          <h3 id="meeting-label">Meeting</h3>
          {client && <span className="muted small">owner {client.owner}</span>}
        </div>
        {!client ? (
          <div className="placeholder">Choose a client to see their meetings.</div>
        ) : (
          <div className="meeting-list" role="radiogroup" aria-labelledby="meeting-label">
            {meetings.map((m) => {
              const d = dateParts(m);
              const selected = meetingId === m.meetingId;
              return (
                <label key={m.meetingId} className={`meeting ${selected ? "selected" : ""} ${m.isPast ? "past" : ""}`}>
                  <input type="radio" name="meeting" checked={selected} onChange={() => onMeeting(m.meetingId)} />
                  <span className="date-chip" aria-hidden>
                    <span className="date-day">{d?.day ?? "–"}</span>
                    <span className="date-month">{d?.month ?? ""}</span>
                  </span>
                  <span className="meeting-main">
                    <span className="meeting-subject">{m.subject}</span>
                    <span className="meeting-meta">{timePart(m.display)}</span>
                    <span className="meeting-tags">
                      <span className={`pill ${m.isPast ? "grey" : "green"}`}>{m.isPast ? "Past" : "Upcoming"}</span>
                      <span className="pill">{m.meetingId}</span>
                      {m.opportunityId ? <span className="pill blue">Deal {m.opportunityId}</span> : <span className="pill grey">No deal linked</span>}
                    </span>
                  </span>
                </label>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
