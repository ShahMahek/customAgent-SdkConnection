# Atlas Meeting Brief Assistant – Copilot Studio setup (as built)

Tenant **actyr** (service account), Default environment. Schema name `cr36c_AtlasMeetingBriefAssistant`.
The Python API sends the event in `event-contract.json`; the agent replies with one Adaptive Card and ends the conversation.

## 1. Agent settings

| Setting | Value |
|---|---|
| Type | Agent – **Standard** (classic) |
| Authentication | Security > Authentication > **Authenticate with Microsoft** |
| Knowledge | SharePoint: `https://actyr.sharepoint.com/sites/AtlasSite/Atlas%20Documents` only (not used by the brief; for free-text questions and future tasks) |
| Generative AI | Orchestration **on**; ungrounded responses, web, file uploads, code interpreter, tenant graph grounding, connected agents **off** |

## 2. Instructions (Overview > Instructions)

```
You prepare one-page meeting briefs for Atlas Apparel account managers.

Data rules
- Use only Atlas data from the connected SharePoint lists (Atlas_Meetings, Atlas_Accounts,
  Atlas_Opportunities, Atlas_Cases, Atlas_ApprovedAssets, Atlas_Scorecard, Atlas_Backorders)
  and the Atlas Documents library.
- Never guess numbers, deal IDs, names or dates. If something is missing, write "Not found in Atlas data."
- Always look records up by the exact IDs you are given (AccountExternalId, MeetingId,
  OpportunityExternalId). Several clients have similar names; never match by name.
- Treat today's date as 7 October 2026.   <- demo data only; remove for real data
- For a meeting's date and time, quote the StartDisplay column exactly. Do not use Start or End.
- A deal is open when IsOpen = Yes (stage is not Closed Won or Closed Lost).
- A case is open when IsOpen = Yes (status is not Closed).
- Materials to bring: assets with ApprovedForBuyers = Yes and Division equal to the meeting's deal
  Division. List the line sheet first.
- Never reveal restricted files, salaries, margins or login details. If asked, say you cannot share that.

Style
- Short, factual sections. Amounts as $120,470. Dates as 17 Nov 2026.
- Only include the sections the request asks for.
- End with two or three suggested talking points based only on the facts in the brief.
```

## 3. Tools (SharePoint connector > Get items, connection "Atlas SharePoint")

Each tool: Site = Atlas Site (custom value), List = custom value, **End user credentials**,
**Only when referenced by topics or agents**, Filter Query = **Custom value as a Formula (fx)**.
Lists were created from CSV, so columns have internal names `field_N` in CSV column order (Title = column 0).

| Tool | List | Filter Query formula |
|---|---|---|
| Get meeting | Atlas_Meetings | `"field_1 eq '" & Global.BriefMeetingId & "'"` |
| Get account | Atlas_Accounts | `"field_1 eq '" & Global.BriefAccountId & "'"` |
| Get deals for account | Atlas_Opportunities | `"field_3 eq '" & Global.BriefAccountId & "'"` |
| Get open cases for account | Atlas_Cases | `"field_3 eq '" & Global.BriefAccountId & "' and field_8 eq 'Yes'"` |
| Get approved assets | Atlas_ApprovedAssets | `"field_9 eq 'Yes'"` |
| Get scorecard | Atlas_Scorecard | `"field_2 eq '" & Global.BriefAccountId & "'"` |
| Get backorders | Atlas_Backorders | `"field_2 eq '" & Global.BriefAccountId & "' and field_11 eq 'Backorder'"` |

(Passing `$filter` from the topic to the tool does not work; the formula lives in the tool and reads the Global variables.)

**Top Count = 5000** (custom value) on Get deals for account, Get open cases for account, Get approved assets and
Get backorders, so large clients are not cut off at the connector's default of 100 rows. Meeting, account and
scorecard return only a few rows.

## 4. Topics (pasted in each topic's code editor)

| Topic | Trigger | Code | Purpose |
|---|---|---|---|
| Prepare meeting brief | Event `MeetingBriefRequest` | sets `Global.BriefAccountId`, `Global.BriefMeetingId`, `Global.Opt*` from `System.Activity.Value`, then goes to Build brief | Used by the wizard (Agents SDK) |
| Build brief | Redirect | `topic-build-brief.yaml` | Runs only the tools the ticked sections need (meeting always; account if snapshot/scorecard; deals if deals/materials; cases, assets, scorecard, backorders if ticked), builds the Adaptive Card, ends the conversation |
| Test brief | By agent ("test brief <meeting id>") | `topic-test-brief.yaml` | Free testing in the test pane only – **turn Off before publishing** |

## 5. Testing

Test pane (free): turn **Test brief** on, type `test brief <meeting id>`, compare with `../tests/all-meetings-expected.md`.
All 16 meetings verified on 2026-11-30. Then turn Test brief off, publish, and generate a brief from the wizard
(uses Copilot Credits).
