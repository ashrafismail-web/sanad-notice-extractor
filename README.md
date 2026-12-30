# Sanad Notice Extractor — MCP / API tool pack

One narrow Sanad teacher function, packaged for the AI-agent movement:
**turn an Arabic or English school notice into structured deadlines,
actions and a parent-message draft a teacher approves.**

- Deterministic rules engine — no model calls, no network, no storage.
  Same input → same output. Standard-library Python 3.10+, zero dependencies.
- Extracts: category (exam/fees/trip/meeting/homework/holiday/document/
  event), dates (numeric day-first, ISO, Arabic/English month names,
  اليوم/غداً relative days, Arabic-Indic digits ٠١٢٣), times, AED amounts,
  classes, actions (pay/sign/bring/submit/attend/register/reply/prepare),
  items to bring, locations.
- Privacy-safe: detected phone / email / Emirates-ID-like / long numbers are
  redacted from every echoed field and flagged in `pii_redacted`.
- Honest by design: `needs_human_review: true` on every result, ambiguity
  and past-date warnings, a teacher checklist. Nothing is sent to parents.
- Prototype status: demonstrated concept from the Sanad teacher agent shown
  in a paid 3-day teacher AI course, 28–30 Dec 2026. **No users, customers,
  revenue or school integrations are claimed.** Demo data only.

## Run locally

```bash
cd workspace/sanad-mcp-api
python3 -m unittest discover -s tests -v     # 7 tests
python3 run_demo.py                          # synthetic demo notices

# HTTP API
PYTHONPATH=src python3 -m sanad_notice.server 8080
curl -s localhost:8080/health
curl -s -X POST localhost:8080/v1/extract -H 'Content-Type: application/json' \
  -d '{"text":"اختبار الرياضيات للصف 5-A يوم 15/01/2027 الساعة 9 صباحاً، يرجى إحضار قلم وآلة حاسبة.","reference_date":"2026-12-30"}'

# MCP server (stdio JSON-RPC: initialize, tools/list, tools/call)
PYTHONPATH=src python3 -m sanad_notice.mcp_server
```

Optional: set `SANAD_API_KEY` to require an `X-API-Key` header on
`POST /v1/extract` (a marketplace gateway normally meters in front).

## Files

| File | Purpose |
|---|---|
| `src/sanad_notice/extractor.py` | Deterministic extraction engine |
| `src/sanad_notice/mcp_server.py` | MCP stdio server, tool `extract_school_notice` |
| `src/sanad_notice/server.py` | HTTP API (`/health`, `/v1/extract`), no body logging |
| `openapi.yaml` | OpenAPI 3 spec for API.market-style listing |
| `examples/demo-notices.json` | Synthetic demo notices (no real people) |
| `tests/test_extractor.py` | 7 unit tests incl. PII redaction + MCP calls |
| `LISTING.md` | English-first marketplace listing copy |
| `PRICING.md` | Pricing plans + meter math (AED 14k / 400k) |
| `RIGHTS-PRIVACY.md` | Rights, licence posture, privacy notes |
| `PUBLISH-STEPS.md` | Exact MCPize / API.market publish checklists |

## Known limits (state these in any listing)

- Rule-based: unusual phrasing can be missed; confidence/warnings surface it.
- Numeric dates are read day-first (UAE convention) and flagged when swappable.
- Parent-message drafts mix extracted Arabic items into the English draft.
- Not a translation, OCR, or messaging product; text in, structure out.
MCPize deployment: Sanad Notice Extractor (slug sanad-notice), free tier + School US$19/month.
