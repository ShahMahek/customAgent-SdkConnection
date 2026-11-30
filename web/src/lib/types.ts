// Mirrors api/app/models.py

export interface Meeting {
  meetingId: string;
  subject: string;
  start: string;
  timeZone: string;
  display: string;
  isPast: boolean;
  opportunityId: string | null;
}

export interface Client {
  accountId: string;
  name: string;
  tier: string;
  channel: string;
  owner: string;
  meetings: Meeting[];
}

export interface ClientsResponse {
  demoToday: string;
  clients: Client[];
}

export interface BriefOptions {
  accountSnapshot: boolean;
  dealsAndDiscounts: boolean;
  openCases: boolean;
  materialsToBring: boolean;
  scorecard: boolean;
  backorders: boolean;
}

export interface BriefRequest {
  task: "client_meeting_brief";
  accountId: string;
  meetingId: string;
  options: BriefOptions;
}

export interface BriefResponse {
  card: Record<string, unknown>;
  elapsedMs: number;
  conversationId: string | null;
  warnings: string[];
  /** true when the card is Copilot Studio's one-time "Connect to continue" (consent) card */
  consentRequired: boolean;
}

export interface ConnectionCheck {
  signedInAs: string;
  copilotStudioAccess: boolean;
}
