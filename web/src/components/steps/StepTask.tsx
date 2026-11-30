"use client";

import { IconBrief } from "../Icons";

export type TaskId = "client_meeting_brief";

export function StepTask({ value, onChange }: { value: TaskId | null; onChange: (t: TaskId) => void }) {
  const selected = value === "client_meeting_brief";
  return (
    <div className="task-grid">
      <button
        type="button"
        className={`task ${selected ? "selected" : ""}`}
        aria-pressed={selected}
        onClick={() => onChange("client_meeting_brief")}
      >
        <span className="task-icon"><IconBrief size={22} /></span>
        <span className="task-title">Prepare a client meeting brief</span>
        <span className="task-text">One page with the meeting, account, deals, cases and what to bring.</span>
      </button>
    </div>
  );
}
