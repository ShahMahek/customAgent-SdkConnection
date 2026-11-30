"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { BriefOptions, BriefResponse, Client } from "@/lib/types";
import { useAuth } from "./AuthProvider";
import { BriefCard, type BriefCardHandle } from "./BriefCard";
import {
  IconArrowLeft, IconArrowRight, IconCheck, IconCopy, IconLogout, IconPrint, IconRefresh, IconSliders, IconSpark,
} from "./Icons";
import { StepClientMeeting } from "./steps/StepClientMeeting";
import { OPTION_LABELS, StepOptions } from "./steps/StepOptions";
import { StepReview } from "./steps/StepReview";
import { StepTask, type TaskId } from "./steps/StepTask";

const STEPS = [
  { label: "Task", title: "What do you want to do?" },
  { label: "Client & meeting", title: "Which client and meeting?" },
  { label: "Options", title: "What should the brief include?" },
  { label: "Review", title: "Check and generate" },
  { label: "Brief", title: "Your meeting brief" },
];
const DEFAULT_OPTIONS: BriefOptions = {
  accountSnapshot: true,
  dealsAndDiscounts: true,
  openCases: true,
  materialsToBring: true,
  scorecard: false,
  backorders: false,
};
const AGENT_STEPS = ["Meeting", "Client", "Deals", "Cases", "Materials", "Brief card"];

type Result =
  | { state: "idle" }
  | { state: "loading"; startedAt: number }
  | { state: "done"; data: BriefResponse }
  | { state: "consent"; data: BriefResponse }
  | { state: "error"; message: string; status: number };

const initials = (name: string) =>
  name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]?.toUpperCase()).join("") || "?";

export function Wizard() {
  const { userName, userEmail, getToken, signOut } = useAuth();

  const [step, setStep] = useState(0);
  const [task, setTask] = useState<TaskId | null>("client_meeting_brief");
  const [clients, setClients] = useState<Client[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [link, setLink] = useState<{ state: "checking" | "ok" | "error"; message?: string }>({ state: "checking" });
  const [accountId, setAccountId] = useState<string | null>(null);
  const [meetingId, setMeetingId] = useState<string | null>(null);
  const [options, setOptions] = useState<BriefOptions>(DEFAULT_OPTIONS);
  const [result, setResult] = useState<Result>({ state: "idle" });
  const [seconds, setSeconds] = useState(0);
  const [copied, setCopied] = useState(false);
  const cardRef = useRef<BriefCardHandle>(null);
  const bodyRef = useRef<HTMLElement>(null);

  const loadClients = useCallback(() => {
    setLoadError(null);
    setClients(null);
    api
      .clients(getToken)
      .then((r) => setClients(r.clients))
      .catch((e: Error) => setLoadError(e.message));
  }, [getToken]);

  const checkLink = useCallback(() => {
    setLink({ state: "checking" });
    api
      .connectionCheck(getToken)
      .then(() => setLink({ state: "ok" }))
      .catch((e: Error) => setLink({ state: "error", message: e.message }));
  }, [getToken]);

  // Connection check once when the page opens. React Strict Mode (development only) runs effects
  // twice; the ref guards keep each call to one.
  const linkChecked = useRef(false);
  useEffect(() => {
    if (linkChecked.current) return;
    linkChecked.current = true;
    checkLink();
  }, [checkLink]);

  // Clients are loaded only when the user reaches the "Client & meeting" step, then kept.
  const clientsRequested = useRef(false);
  useEffect(() => {
    if (step !== 1 || clientsRequested.current) return;
    clientsRequested.current = true;
    loadClients();
  }, [step, loadClients]);

  // Elapsed-seconds counter while the agent is working
  useEffect(() => {
    if (result.state !== "loading") return;
    const id = setInterval(() => setSeconds(Math.floor((Date.now() - result.startedAt) / 1000)), 500);
    return () => clearInterval(id);
  }, [result]);

  // Bring the new step into view (matters on phones)
  useEffect(() => {
    if (step > 0 && window.innerWidth < 900) bodyRef.current?.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [step]);

  const client = clients?.find((c) => c.accountId === accountId) ?? null;
  const meeting = client?.meetings.find((m) => m.meetingId === meetingId) ?? null;
  const canNext = [!!task, !!client && !!meeting, true, true][step] ?? false;
  const busy = result.state === "loading";

  const showError = (e: unknown) => {
    const status = e instanceof ApiError ? e.status : 0;
    const message =
      status === 401 ? "Your sign-in has expired. Please sign in again." : e instanceof Error ? e.message : "Something went wrong.";
    setResult({ state: "error", message, status });
  };

  const showReply = (data: BriefResponse) =>
    setResult(data.consentRequired ? { state: "consent", data } : { state: "done", data });

  const generate = useCallback(async () => {
    if (!client || !meeting) return;
    setStep(4);
    setCopied(false);
    setSeconds(0);
    setResult({ state: "loading", startedAt: Date.now() });
    try {
      showReply(
        await api.brief(getToken, {
          task: "client_meeting_brief",
          accountId: client.accountId,
          meetingId: meeting.meetingId,
          options,
        }),
      );
    } catch (e) {
      showError(e);
    }
  }, [client, meeting, options, getToken]);

  // The user answered the one-time "Connect to continue" card: send it back, the agent then builds the brief.
  const answerConsent = async (conversationId: string | null, data: Record<string, unknown>) => {
    if (!conversationId) return;
    setSeconds(0);
    setResult({ state: "loading", startedAt: Date.now() });
    try {
      showReply(await api.briefConsent(getToken, conversationId, data));
    } catch (e) {
      showError(e);
    }
  };

  const startOver = () => {
    setStep(0);
    setAccountId(null);
    setMeetingId(null);
    setOptions(DEFAULT_OPTIONS);
    setResult({ state: "idle" });
  };

  const copy = async () => {
    const text = cardRef.current?.text() ?? "";
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const chooseClient = (id: string) => {
    setAccountId(id);
    const c = clients?.find((x) => x.accountId === id);
    const next = c?.meetings.filter((m) => !m.isPast).sort((a, b) => a.start.localeCompare(b.start))[0] ?? c?.meetings[0];
    setMeetingId(next?.meetingId ?? null);
  };

  const included = OPTION_LABELS.filter((o) => options[o.key]);

  return (
    <div className="app">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="logo" aria-hidden>◆</span>
            <span className="brand-name">Client Meeting Brief</span>
          </div>
          <button
            type="button"
            className={`conn ${link.state}`}
            title={link.message ?? "Your sign-in to Copilot Studio"}
            onClick={checkLink}
          >
            <span className="conn-dot" aria-hidden />
            <span className="conn-text">
              {link.state === "checking" ? "Checking…" : link.state === "ok" ? "Connected to Copilot Studio" : "Not connected"}
            </span>
          </button>
          <div className="user">
            <span className="user-avatar" aria-hidden>{initials(userName)}</span>
            <span className="user-text">
              <span className="user-name">{userName}</span>
              <span className="user-mail">{userEmail}</span>
            </span>
            <button className="icon-btn" onClick={signOut} title="Sign out" aria-label="Sign out">
              <IconLogout size={18} />
            </button>
          </div>
        </div>
        {link.state === "error" && (
          <div className="banner error" role="alert">
            <strong>Not connected to Copilot Studio.</strong> {link.message}
          </div>
        )}
      </header>

      <div className="layout">
        {/* Side panel: steps + live summary (desktop); compact progress on phones */}
        <aside className="side">
          <div className="progress-mobile" aria-hidden>
            <span>Step {step + 1} of {STEPS.length}</span>
            <strong>{STEPS[step].label}</strong>
            <span className="progress-bar"><span style={{ width: `${((step + 1) / STEPS.length) * 100}%` }} /></span>
          </div>
          <ol className="steps" aria-label="Progress">
            {STEPS.map((s, i) => (
              <li key={s.label} className={i === step ? "current" : i < step ? "done" : ""} aria-current={i === step ? "step" : undefined}>
                <span className="step-dot">{i < step ? <IconCheck size={14} /> : i + 1}</span>
                <span className="step-label">{s.label}</span>
              </li>
            ))}
          </ol>
          <div className="summary">
            <h4>Your brief</h4>
            <dl>
              <dt>Client</dt>
              <dd>{client ? client.name : <span className="muted">Not chosen yet</span>}</dd>
              <dt>Meeting</dt>
              <dd>{meeting ? <>{meeting.subject}<br /><span className="muted small">{meeting.display}</span></> : <span className="muted">Not chosen yet</span>}</dd>
              <dt>Sections</dt>
              <dd>{included.length ? included.map((o) => o.title).join(", ") : <span className="muted">Meeting details only</span>}</dd>
            </dl>
          </div>
        </aside>

        <main className="panel" ref={bodyRef}>
          <section className="step-body">
            <h2>{STEPS[step].title}</h2>

            {step === 0 && <StepTask value={task} onChange={setTask} />}

            {step === 1 &&
              (loadError ? (
                <div className="alert error" role="alert">
                  <p><strong>Could not load clients from SharePoint.</strong></p>
                  <p>{loadError}</p>
                  <button className="btn" onClick={loadClients}><IconRefresh size={16} /> Try again</button>
                </div>
              ) : !clients ? (
                <div className="skeleton-list" aria-label="Loading clients from SharePoint">
                  <p className="muted small">Loading clients and meetings from SharePoint…</p>
                  {[0, 1, 2, 3].map((i) => <span key={i} className="skeleton" />)}
                </div>
              ) : !clients.length ? (
                <div className="placeholder">No clients with meetings were found in the Atlas SharePoint lists you can access.</div>
              ) : (
                <StepClientMeeting
                  clients={clients}
                  accountId={accountId}
                  meetingId={meetingId}
                  onClient={chooseClient}
                  onMeeting={setMeetingId}
                />
              ))}

            {step === 2 && <StepOptions value={options} onChange={setOptions} />}

            {step === 3 && client && meeting && <StepReview client={client} meeting={meeting} options={options} />}

            {step === 4 && result.state === "loading" && (
              <div className="working" role="status" aria-live="polite">
                <span className="spinner" aria-hidden />
                <div>
                  <p className="working-title">The agent is preparing your brief… <span className="muted">{seconds}s</span></p>
                  <p className="muted small">It reads these from SharePoint as you, then builds the card:</p>
                  <ul className="agent-steps">
                    {AGENT_STEPS.map((s) => <li key={s}>{s}</li>)}
                  </ul>
                  <p className="muted small">Usually 10–30 seconds.</p>
                </div>
              </div>
            )}

            {step === 4 && result.state === "consent" && (
              <div className="consent">
                <div className="alert info">
                  <p><strong>One-time permission needed</strong></p>
                  <p className="no-margin">
                    The agent reads the Atlas SharePoint lists with your own access. Microsoft asks you once to allow
                    this connection. Click <strong>Allow</strong> below and the brief will be prepared. You will not be
                    asked again.
                  </p>
                </div>
                <BriefCard
                  className="brief-card consent-card"
                  card={result.data.card}
                  onSubmit={(data) => answerConsent(result.data.conversationId, data)}
                />
              </div>
            )}

            {step === 4 && result.state === "error" && (
              <div className="alert error" role="alert">
                <p><strong>The brief could not be prepared.</strong></p>
                <p>{result.message}</p>
                <div className="row">
                  {result.status === 401 ? (
                    <button className="btn primary" onClick={signOut}>Sign in again</button>
                  ) : (
                    <button className="btn primary" onClick={generate}><IconRefresh size={16} /> Try again</button>
                  )}
                  <button className="btn" onClick={() => setStep(3)}>Back</button>
                </div>
              </div>
            )}

            {step === 4 && result.state === "done" && (
              <>
                {result.data.warnings.map((w) => (
                  <div key={w} className="alert warn">{w}</div>
                ))}
                <div className="brief-toolbar no-print">
                  <span className="muted small">
                    <IconSpark size={14} /> Prepared by the Copilot Studio agent from SharePoint · {(result.data.elapsedMs / 1000).toFixed(1)}s
                  </span>
                  <div className="row">
                    <button className="btn ghost" onClick={copy}>{copied ? <IconCheck size={16} /> : <IconCopy size={16} />} {copied ? "Copied" : "Copy"}</button>
                    <button className="btn ghost" onClick={() => window.print()}><IconPrint size={16} /> Print / PDF</button>
                  </div>
                </div>
                <div className="print-area">
                  <BriefCard ref={cardRef} card={result.data.card} />
                </div>
              </>
            )}
          </section>

          <footer className="actions no-print">
            {step < 4 ? (
              <>
                <button className="btn" disabled={step === 0} onClick={() => setStep(step - 1)}>
                  <IconArrowLeft size={16} /> Back
                </button>
                {step < 3 ? (
                  <button className="btn primary" disabled={!canNext} onClick={() => setStep(step + 1)}>
                    Next <IconArrowRight size={16} />
                  </button>
                ) : (
                  <button className="btn primary" disabled={!client || !meeting} onClick={generate}>
                    <IconSpark size={16} /> Generate brief
                  </button>
                )}
              </>
            ) : (
              <>
                <button className="btn" onClick={startOver} disabled={busy}>Start over</button>
                <div className="row">
                  <button className="btn" onClick={() => setStep(2)} disabled={busy}><IconSliders size={16} /> Change options</button>
                  <button className="btn primary" onClick={generate} disabled={busy}><IconRefresh size={16} /> Generate again</button>
                </div>
              </>
            )}
          </footer>
        </main>
      </div>
    </div>
  );
}
