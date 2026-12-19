# Would a specific follow-up actually help?

A restaurant ordering platform should compare its existing concise clarification against a targeted confirmation. The immediate user is the conversation designer. The decision owner is the Director of Conversational AI. A misleading proposal can steer a customer toward an unwanted order. An unnecessary clarification can extend the call.

## What can be learned offline

**Week one** — Give a conversation designer a queue of authorized, ambiguous turns. For each proposed confirmation, inspect the competing edits, listen to the caller and compare the proposed basket with the eventual order. Deliver a breakdown of supported cases, disagreements, late responses and exclusions. Start with product and size contrasts. Review every quantity miss before broadening the trial.

Start with a consecutive sample of authorized, completed ordering calls. Count all orders, those with corrections, those with two plausible edits, those supported by the parser and those whose next question changes. Audit exclusions and record the menu, previous prompt, transcript, caller-side audio, cart version, actual reply and confirmed basket. If eligible turns are rare, reassess the business case before integrating.

Use separate people to capture the caller’s objective and perceived emphasis. Preserve disagreement. A simulator may fail to produce the requested stress. A reviewer can assess whether a suggestion is reasonable, but cannot observe how the caller would have responded to a question that was never asked.

## Deadline sensitivity

The [request log](../results/p2-requests.csv) contains 20 successful calls and 14,260 reported input tokens, with a median of 705.5 ms and nearest-rank p95 of 986 ms. The Agreement slider joins the exact clip and run IDs to the archived responses. If a request exceeds the selected deadline, it substitutes the original text policy for that turn. Replay speed is excluded.

| Available time | Responses ready | Specific proposals retained | Exact scripted targets |
| --- | ---: | ---: | ---: |
| 500 ms | 0/20 | 0/6 | 4/20 |
| 750 ms | 11/20 | 3/6 | 7/20 |
| 1,000 ms | 19/20 | 6/6 | 10/20 |

At a fixed **750 ms** response budget, overlapping 100 ms of fallback preparation with scoring would leave 14/20 requests ready and retain 5/6 proposals. With 250 ms of overlap those counts become 19/20 and 6/6. The simulator adds assumed overlap to the available scoring window. The question builder needs the spoken words, so work before a usable transcript is available cannot automatically count toward overlap. A provisional ASR integration must discard requests whose words change. Every archived turn has two edits, so an ambiguity-only filter would skip 0/20 here.

If all 20 requests are additive and uncapped, the wait totals 15.108 seconds. Six changed questions would need to save 2.518 seconds each downstream on average to break even on time alone. This scenario excludes turn detection, speech recognition, synthesis and concurrent work. It does not establish savings.

## What would pay for the service?

At [Hume's published rate](https://dev.hume.ai/audio-decisions/docs/billing) of $0.47 per million input tokens, 14,260 tokens cost an estimated **$0.00670 for the 20 requests**. That averages 713 tokens, or **$0.000335 per scored turn** and $0.335 per 1,000 similar requests. A customer call may have zero, one or several eligible turns. Multiply the cost per scored turn by the average number scored per customer call. Reprice longer clips and use the customer's contracted rate for a real forecast.

> Monthly incremental value = eligible orders × (verified errors avoided per eligible order × marginal cost per error + net seconds saved per eligible order × marginal cost per second) − monthly inference, integration and operating costs.

Compute net time after waiting for the model. Count labor once if the remake estimate already includes staff time. Never project the six changed questions out of 20 scripted turns onto restaurant traffic. Stop if the observed volume is too small or if a concise clarification works as well at lower cost.

## Trial design

1. In shadow mode, filter eligible turns, validate the reviewed transcript and enumerate allowed changes. Use one Hume request with the five frozen questions. Combine the probabilities with the current order. Compare proposals with a concise text question that offers both valid changes.
2. In an authorized controlled trial, randomize by eligible order. Preserve the assigned policy throughout the call. Include timeouts and fallback cases. Match the voices and prompt style. If audio is unclear, state is stale or a result arrives late, use the existing safe fallback. Require fresh customer confirmation of the whole basket. A separate order service owns writes.
3. Measure the proportion of eligible orders resolved correctly after one follow-up with no further correction through checkout. Check intended versus final basket independently. Track wrong proposals, misaccepted suggestions, remakes, elapsed time, transfers and abandonment. Count unresolved orders and report missing outcome data. Compare by site, speaker, channel, noise and menu.
4. Set acceptable error and delay limits with the buyer before the trial. Estimate net value from the difference in observed cost per order, eligible volume and fixed integration cost. Include inference, rework and handling time once each. Keep the concise question if it performs as well at lower cost.

## Production handoff

1. Capture the caller's channel, the transcript, prior prompt and a versioned basket. Only request a decision for an eligible ambiguity. This prompt needs the spoken words. Once they are available, overlap the request with preparation of the fallback response. Starting before transcription finishes would require a separately tested prompt.
2. Let the application constrain edits and check the probabilities. Discard a late result or a stale basket. If the words, audio or cart are uncertain, ask for clarification or a repeat. The voice agent can phrase an approved question. Require explicit customer confirmation before the ordering service writes anything.
3. Monitor correct resolution through checkout, mistaken acceptance, remakes, p50 and p95 end-to-end response time, timeouts, billed tokens and cost per customer call. Audit shifts in scores and errors by site, device, noise and speaker group. A high confirmation rate can hide mistaken acceptance.
4. Version the questions and rules, deduplicate compatible requests and cap concurrency. Recheck low-risk cases at random. Multiple workers need a shared limiter. The app's deadline slider is an offline simulation.

Before using customer calls, document permission for recording and processing, restrict access to the review team, remove unnecessary identifiers and set deletion dates for audio, transcripts and exports. Confirm provider retention settings separately. [Hume's run records](https://dev.hume.ai/audio-decisions/reference/runs/get) can include the submitted context and questions.

## Analyze a completed trial

Use a single de-identified row for every randomized eligible order, including abandoned, timed-out and unresolved cases. Record the actual assigned arm even if the agent fell back to text. Generate the CSV header and run the local aggregator after filling it in.

```sh
mkdir -p private
.venv/bin/python -m tools.pilot --template > private/orders-template.csv
.venv/bin/python -m tools.pilot --orders private/orders.csv
```

- Use a unique opaque `order_id` and `arm` of `text` or `audio`. Do not include names, recordings or transcripts.
- Count all agent `followups` from the ambiguous request through resolution or termination. Set `checkout_correct` to 1, 0 or `unknown` from an independent basket check. Use 0 or 1 for each other flag, including `later_correction` after the first follow-up and `misaccepted` for a wrong proposal the caller accepted.
- Measure `elapsed_ms` from end of caller speech to start of the first response, or to termination if no response. Enter nonnegative handling, inference and rework costs in one currency without double counting.
- The primary rate counts exactly one follow-up, correct checkout and no later correction over **all eligible orders**. Unknown outcomes remain in the denominator and have their own count. Cost per correct checkout divides the entire arm’s cost by confirmed correct checkouts, including multi-turn resolutions. It is undefined when none succeeded.

The CLI reports descriptive results by arm. It cannot validate randomization, measure counterfactual savings or replace a powered analysis. No customer records ship with this repository.
