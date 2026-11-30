# All 16 meetings – expected brief (test pane checklist)

Type each command in the Copilot Studio test pane (New test session each time). All six options are on.
Expected values come from the Atlas source data (same rules as the agent).

| # | Type this | Client | Meeting | This deal | Other open deals (pending discounts) | Open cases | What to bring (first) | Scorecard | Backorders |
|---|---|---|---|---|---|---:|---|---|---|
| 1 | `test brief cb-cal5` | Brightway Fashion (SF-ACC-0096) | CB-CAL5 · 15 Oct 2026 | SF-OPP-0587 · PO Committed | 0 | 1 | LineSheet_Intimates_Fall2026.pdf | Not found | Not found |
| 2 | `test brief cal3` | Coastal Outfitters (SF-ACC-0005) | CAL3 · 11 Sep 2026 (past) | SF-OPP-0700 · PO Committed | 8 (pending: SF-OPP-0032 9%) | 1 | LineSheet_SnugLayer_Layering_Fall2026.pdf +2 | 2026-09 82.7 (Amber) | 55 lines, 417,326 units |
| 3 | `test brief cb-cal1` | Coastal Outfitters Unit 166 (SF-ACC-0166) | CB-CAL1 · 9 Oct 2026 | SF-OPP-0840 · PO Committed | 2 (pending: SF-OPP-0385 12%) | 0 | LineSheet_Sleepwear_Fall2026.pdf | Not found | Not found |
| 4 | `test brief cb-cal8` | Copperfield Stores (SF-ACC-0020) | CB-CAL8 · 21 Oct 2026 | SF-OPP-0005 · Prospecting | 1 | 0 | LineSheet_Sleepwear_Fall2026.pdf | Not found | Not found |
| 5 | `test brief cb-cal2` | Crestwood Stores (SF-ACC-0029) | CB-CAL2 · 13 Oct 2026 | No deal linked | 6 | 1 | No deal → no division | Not found | Not found |
| 6 | `test brief lo-cal3` | Crestwood Stores (SF-ACC-0029) | LO-CAL3 · 27 Oct 2026 | SF-OPP-0291 · Line Review | 5 | 1 | LineSheet_Kids_Fall2026.pdf | Not found | Not found |
| 7 | `test brief cb-cal4` | Fairfax Fashion (SF-ACC-0024) | CB-CAL4 · 15 Oct 2026 | No deal linked | 4 | 1 | No deal → no division | Not found | Not found |
| 8 | `test brief cb-cal7` | Fairfax Trading Co (SF-ACC-0216) | CB-CAL7 · 20 Oct 2026 | SF-OPP-0810 · PO Committed | 1 | 1 | LineSheet_SnugLayer_Layering_Fall2026.pdf +2 | Not found | Not found |
| 9 | `test brief cb-cal6` | Grandview Marketplace Unit 134 (SF-ACC-0134) | CB-CAL6 · 16 Oct 2026 | No deal linked | 4 (pending: SF-OPP-0991 14%) | 2 | No deal → no division | Not found | Not found |
| 10 | `test brief cb-cal3` | Grandview Outfitters (SF-ACC-0059) | CB-CAL3 · 14 Oct 2026 | No deal linked | 1 (pending: SF-OPP-0838 14%) | 0 | No deal → no division | Not found | Not found |
| 11 | `test brief cal4` | Halcyon Stores (SF-ACC-0002) | CAL4 · 8 Sep 2026 (past) | SF-OPP-0002 · Negotiation | 8 (pending: SF-OPP-0806 11%) | 2 | LineSheet_Intimates_Fall2026.pdf | 2026-09 87.2 (Amber) | 47 lines, 349,860 units |
| 12 | `test brief cb-cal9` | Halcyon Stores (SF-ACC-0002) | CB-CAL9 · 21 Oct 2026 | SF-OPP-0223 · Prospecting | 8 (pending: SF-OPP-0002 14%, SF-OPP-0806 11%) | 2 | LineSheet_Sleepwear_Fall2026.pdf | 2026-09 87.2 (Amber) | 47 lines, 349,860 units |
| 13 | `test brief cal1` | MegaMart (SF-ACC-0001) | CAL1 · 10 Sep 2026 (past) | SF-OPP-0001 · Closed Won | 4 | 4 | LineSheet_Sleepwear_Fall2026.pdf | 2026-09 80.8 (Amber) | 34 lines, 259,506 units |
| 14 | `test brief yh-cal1` | MegaMart (SF-ACC-0001) | YH-CAL1 · 8 Oct 2026 | No deal linked | 4 | 4 | No deal → no division | 2026-09 80.8 (Amber) | 34 lines, 259,506 units |
| 15 | `test brief lo-cal2` | Silverline Marketplace (SF-ACC-0120) | LO-CAL2 · 20 Oct 2026 | SF-OPP-0904 · Line Review | 4 (pending: SF-OPP-0485 15%, SF-OPP-0785 10%) | 0 | LineSheet_SnugLayer_Layering_Fall2026.pdf +2 | Not found | Not found |
| 16 | `test brief rs-cal2` | Vantage Retail Group Unit 244 (SF-ACC-0244) | RS-CAL2 · 9 Oct 2026 | SF-OPP-0288 · Prospecting | 3 (pending: SF-OPP-0822 6%) | 1 | LineSheet_Sleepwear_Fall2026.pdf | Not found | Not found |

All 16 verified in the Copilot Studio test pane on 2026-11-30 – every brief matched these expected values.
Fixes made during testing: "approved (within AM authority)" wording, "No discount" deals show no discount,
"Pending - exceeds policy maximum" wording, empty client attendees → "None listed", no-deal meetings explain
"What to bring", blank number columns no longer show "Score 0 ()", closed "this deal" gets no "move forward"
talking point and "Next step: None", and "This deal" now shows its own discount status.
