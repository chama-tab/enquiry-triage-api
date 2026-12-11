# Enquiry Triage API

![tests](https://github.com/chama-tab/enquiry-triage-api/actions/workflows/tests.yml/badge.svg)

A small Python API that sorts incoming estate and letting agent enquiries. Send it the message, and it returns what kind of enquiry it is, how urgent it is, the details worth keeping, and a drafted reply for a person to check and send.

Built for independent letting agents who get flooded with portal and website enquiries over the weekend and answer them all by hand on Monday.

```
POST /triage
"Is the 2 bed on Elvet Bridge DH1 3AA still available? Could I view Saturday morning? Jess, 07712 345678"
```
```json
{
  "category": "viewing_request",
  "urgency": "medium",
  "needs_human": false,
  "contact": { "name": "Jess Smith", "email": null, "phone": "07712 345678" },
  "property_reference": "DH1 3AA",
  "requested_times": ["Saturday morning"],
  "reply_draft": "Hi Jess, thanks for your interest. I'd be happy to arrange a viewing...",
  "confidence": 0.5,
  "engine": "rules"
}
```

## How it works

```
enquiry ──► FastAPI (/triage) ──► Claude, forced tool call ──► Pydantic-validated Triage
                                      │ fails or no key
                                      └──► offline rules engine
```

- **Typed in and out.** `Enquiry` and `Triage` are Pydantic models. Bad input gets a 422, and the model's output is validated before it leaves the API.
- **Structured output with tool use.** Claude has to call a `record_triage` tool whose input schema *is* the `Triage` model, so it can only answer with valid JSON in the right shape.
- **Never loses an enquiry.** If the model call fails, the API falls back to the rules engine instead of erroring.
- **Safe by default.** Complaints, deposit disputes, legal threats and emergencies set `needs_human: true`. The prompt tells the model never to invent details or promise prices or dates, and the enquiry text is treated as data rather than instructions.
- **Runs without a key.** With no `ANTHROPIC_API_KEY`, the keyword-based rules engine handles everything, so tests, CI and demos work offline.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env        # optional: add ANTHROPIC_API_KEY
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for the interactive docs, or:

```bash
curl -X POST localhost:8000/triage \
  -H "Content-Type: application/json" \
  -d '{"text": "I can smell gas in the hallway near the meter", "source": "email"}'
```

| Variable | What it does |
| --- | --- |
| `ANTHROPIC_API_KEY` | Turns on Claude. Without it, the rules engine is used. |
| `ANTHROPIC_MODEL` | Model to use (default `claude-haiku-5-5`). |
| `AGENCY_NAME` | Name used to sign off drafted replies. |
| `TRIAGE_API_KEY` | If set, callers must send it in the `X-API-Key` header. |

## Tests and evals

```bash
pytest -q                          # API, rules and LLM parsing (LLM is faked, no network)
python -m evals.run_evals          # rules engine against 20 labelled enquiries
python -m evals.run_evals --llm    # same set through Claude (needs a key)
```

`evals/enquiries.jsonl` holds 20 synthetic enquiries labelled with the right category and urgency, covering viewings, repairs, emergencies, valuations, landlords, tenancy questions, complaints and noise. The rules engine scores 90% on category, but it was written against this set, so that number is flattering. The real test is unseen phrasing, which is what the LLM path is for. `--min-category` makes the eval fail below a threshold, so it can gate CI.

## Deploy

`render.yaml` deploys it to Render as-is: new Blueprint, point it at this repo, add `ANTHROPIC_API_KEY` and `TRIAGE_API_KEY`. Any host that runs `uvicorn app.main:app` works.

## Roadmap

- [ ] Grow the eval set from real (anonymised) enquiries and track LLM accuracy over time
- [ ] Webhook mode: accept a forwarded email and post the result to a sheet or CRM
- [ ] Per-agency config for reply tone, office hours and emergency numbers
- [ ] Rate limiting and request logging with Langfuse

## Why I built it

I'm a Computer Science student at Durham building small AI systems for local businesses through [Thryvio](https://thryvio.co.uk). A letting agent told me their biggest headache is weekend enquiries piling up and Monday going on answering them. This is the core of the fix, kept small and testable.

MIT licensed.
