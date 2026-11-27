# Support Ticket Triage Agent

![Banner: paper tickets fall into a black funnel, and three arrows carry them to a red tray with a service bell, a yellow tray, and a white tray](docs/banner.png)

A FastAPI service that triages customer support messages, calls two internal tools, and decides whether to auto-respond, route the ticket to a specialist team, or escalate it to a human.

Portfolio: https://suphanut.pages.dev

## What it does

- Takes one customer message per request on `POST /v1/chat`.
- Classifies urgency as `critical`, `high`, `medium`, or `low`.
- Extracts the product, an issue type key (for example `billing_payment_failed`), the sentiment (`angry`, `frustrated`, `neutral`, or `happy`), and the language (`en`, `th`, or `mixed`).
- Calls two tools on every turn:
  - `customer_history`: reads the customer's plan, region, seats, tenure, flags, and notes from mock data.
  - `kb_search`: scores the mock FAQ and docs by keyword matches and returns the top 3.
- Decides the `next_action`: `auto_respond`, `route_to_specialist`, or `escalate_to_human`. It also returns the `route_team` from the specialist map.
- Writes a reply to the customer, mainly in Thai.
- Keeps multi-turn conversations by `conversation_id` in an in-memory store.
- Runs tools only from an allowlist. The registry blocks unknown tool names.

### Two modes

- **LLM mode** runs when `OPENAI_API_KEY` is set. The app sends the system prompt (`app/agent/prompt.py`), the last 6 messages, and the new message to the OpenAI Chat Completions API. It expects one JSON object with `triage`, `tool_calls` (at least 2), `decision`, and `reply`. The app uses the LLM's triage and reply.
- **Rule-based mode** runs when no key is set, or when the LLM call or its output check fails. Keyword rules in `app/agent/rules.py` do the triage, and a Thai template in `app/agent/orchestrator.py` writes the reply.

In both modes, the app itself runs the two tools, and the rules in `app/agent/decision.py` choose the next action. The LLM's own decision is not used. You can run and test the whole service without an OpenAI API key.

### Decision flow

`app/agent/decision.py` checks these rules in order and uses the first match:

1. Urgency is `critical`, and the customer is on the `enterprise` plan, has 20 or more seats, or is flagged VIP: `escalate_to_human`.
2. Urgency is `critical`, or the specialist map gives the issue type `critical` priority: `escalate_to_human`.
3. Issue type is `billing_duplicate_charges`: `route_to_specialist` to `billing-support`.
4. Issue type is `infra_login_error_500` or `infra_region_outage_suspected`: `route_to_specialist` to `infra-oncall`.
5. The specialist map gives the issue type a team with `high` or `medium` priority: `route_to_specialist` to that team.
6. Anything else: `auto_respond`.

In rule-based mode, urgency also rises to `critical` when the last 4 messages contain 3 or more escalation keywords (such as `still`, `urgent`, `dispute`, or `demo`) and the current urgency is `medium` or `high`.

## Why

The code describes the project as a homework assignment: build an AI agent API that triages support tickets, uses at least two tools per turn, and decides the next step. The rule-based fallback lets the API run and pass its tests without an OpenAI API key.

## Tech stack

- Python 3.10 or later
- FastAPI and Uvicorn
- Pydantic v2
- python-dotenv
- OpenAI Python SDK (LLM mode only)
- pytest, with httpx for the FastAPI test client

## How to run

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # macOS and Linux
   .venv\Scripts\activate           # Windows
   ```

2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Optional: set environment variables in your shell or in a `.env` file in the repo root. The app loads `.env` with python-dotenv.

   | Name | Purpose |
   | --- | --- |
   | `OPENAI_API_KEY` | Turns on LLM mode. Leave it unset for rule-based mode. |
   | `OPENAI_MODEL` | OpenAI model name. The default is `gpt-4o-mini`. |
   | `DATA_DIR` | Folder with the mock data. The default is `data`. |
   | `LOG_LEVEL` | Log level. The default is `INFO`. |
   | `APP_ENV` | Environment name. The app only writes it to the startup log. The default is `dev`. |
   | `HOST`, `PORT` | Read into the settings, but not used. Pass `--host` and `--port` to Uvicorn instead. |

4. Start the API:

   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

5. Check that it runs:

   ```bash
   curl http://localhost:8000/health
   ```

   The response is `{"status":"ok"}`. FastAPI also serves interactive API docs at `http://localhost:8000/docs`.

6. Run the tests from the repo root:

   ```bash
   pytest -q
   ```

   The suite has 8 tests. The tests do not mock OpenAI, so unset `OPENAI_API_KEY` to keep them offline and in rule-based mode.

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Returns `{"status": "ok"}`. |
| `POST` | `/v1/chat` | Runs one triage turn. The body has `conversation_id`, `customer_id`, and `message` (required, not empty). |
| `GET` | `/v1/conversations/{conversation_id}` | Returns the stored conversation state: messages, last triage, last tools used, last next action, and last reply. Returns `404` if the conversation does not exist. |

## Example

The message is made up. `cust_003` is a mock customer in `data/customers/customer_profiles.json` (Pro plan, 1 seat, not VIP). This output comes from rule-based mode.

Request:

```bash
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id": "conv_demo_001", "customer_id": "cust_003", "message": "Dark mode is still light after I set System Default. Is this a bug?"}'
```

Response (the `debug` field and two of the three KB results are left out):

```json
{
  "conversation_id": "conv_demo_001",
  "triage": {
    "urgency": "medium",
    "product": "Appearance/Theming",
    "issue_type": "ui_dark_mode_bug",
    "sentiment": "frustrated",
    "language": "en",
    "confidence": 0.65
  },
  "tools_used": [
    {
      "tool_name": "customer_history",
      "success": true,
      "data": {
        "customer_id": "cust_003",
        "plan": "pro",
        "region": "global",
        "seats": 1,
        "tenure_months": 5,
        "previous_tickets": 0,
        "flags": { "vip": false, "beta_features_enabled": false },
        "notes": "Active Pro user asking about dark mode availability, possible UI bug, and feature request for scheduled dark mode."
      },
      "error": null
    },
    {
      "tool_name": "kb_search",
      "success": true,
      "data": {
        "query": "Dark mode is still light after I set System Default. Is this a bug? | ui_dark_mode_bug | Appearance/Theming",
        "results": [
          {
            "id": "faq_dark_mode_system_default",
            "title": "System Default theme does not switch to dark mode",
            "snippet": "If your system is set to dark mode but the app remains in light mode, this may be a known issue. Please ensure you are on the latest version and report the behavior to support with your OS and app version.",
            "source": "faq"
          }
        ]
      },
      "error": null
    }
  ],
  "next_action": "route_to_specialist",
  "route_team": "product-support",
  "reply": "ขออภัยในความไม่สะดวกครับ กำลังส่งต่อให้ทีมที่เกี่ยวข้อง (product-support)\nรบกวนแจ้งเวอร์ชันแอปและ macOS ที่ใช้อยู่ เพื่อช่วยตรวจสอบปัญหา theme ได้ครับ\n\nข้อมูลอ้างอิง: If your system is set to dark mode but the app remains in light mode, this may be a known issue. Please ensure you are on the latest version and report the behavior to support with your OS and app version."
}
```

The Thai reply comes from the template in `app/agent/orchestrator.py`. In English:

- `ขออภัยในความไม่สะดวกครับ กำลังส่งต่อให้ทีมที่เกี่ยวข้อง (product-support)`: "Sorry for the inconvenience. I am passing this to the right team (product-support)."
- `รบกวนแจ้งเวอร์ชันแอปและ macOS ที่ใช้อยู่ เพื่อช่วยตรวจสอบปัญหา theme ได้ครับ`: "Please tell us your app version and macOS version so we can check the theme problem."
- `ข้อมูลอ้างอิง:`: "Reference:"

## Project structure

```text
support-ticket-triage-agent/
├─ app/
│  ├─ api/v1/              # API routes (chat, health)
│  ├─ agent/               # prompt, rules, decision, orchestrator
│  ├─ tools/               # tool registry and implementations
│  ├─ schemas/             # Pydantic schemas
│  ├─ services/            # data loader, memory store, LLM wrapper
│  └─ core/                # config, logging
├─ data/                   # customers, KB, routing, tickets
├─ tests/                  # pytest tests
├─ docs/                   # banner.png, system_prompt.md, writeup.md
├─ pytest.ini
├─ requirements.txt
└─ README.md
```

## Mock data

All mock data is in the `data/` folder. It stands in for real systems such as a CRM and a knowledge base.

- `customers/customer_profiles.json`: three mock customer profiles.
- `kb/faq.json`: FAQ entries.
- `kb/docs.json`: longer docs and runbooks.
- `routing/specialist_map.json`: the team and priority for each issue type.
- `tickets/sample_tickets.json`: sample ticket conversations. The app code does not use this file.

## Documentation

- [system_prompt.md](docs/system_prompt.md): the system prompt that controls the agent's behavior.
- [writeup.md](docs/writeup.md): a technical write-up of the design.

## Limits

- Conversations and loaded data live in memory. A restart clears them, and they do not work across several worker processes.
- The rule-based mode matches fixed keyword lists. Many phrasings, especially in Thai, do not match. For example, a Thai message about a failed Pro upgrade with several pending charges gets `low` urgency and `billing_payment_failed`, because the duplicate-charge rule looks for English words and digits.
- `kb_search` tokenizes only the letters a to z and the digits 0 to 9, so Thai words never match. Matches come from English words in the message and from the issue type and product that the app adds to the query.
- The rule-based reply is always in Thai, even for English messages. The English template in the code never runs.
- In LLM mode, the app checks only that the required keys exist. If the LLM returns a value outside the schema, for example an unknown urgency, the request fails with HTTP 500.
- With the shipped specialist map, decision rules 3 and 4 never run. The map gives those issue types `critical` priority, so rule 2 escalates them first.
- `HOST` and `PORT` have no effect.
- The API has no authentication. Anyone who can reach it can read any conversation with `GET /v1/conversations/{conversation_id}`.
- If the customer is not in the mock data, `customer_history` returns `success: false` and the turn continues without a profile.

## Licence

This repository has no licence file, so default copyright applies.
