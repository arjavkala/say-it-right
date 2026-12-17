# Would a specific follow-up actually help?

A restaurant ordering platform should compare its existing concise clarification against a targeted confirmation. The immediate user is the conversation designer. The decision owner is the Director of Conversational AI. A misleading proposal can steer a customer toward an unwanted order. An unnecessary clarification can extend the call.

## What can be learned offline

Start with a consecutive sample of authorized, completed ordering calls. Count all orders, those with corrections, those with two plausible edits, those supported by the parser and those whose next question changes. Audit exclusions and record the menu, previous prompt, transcript, caller-side audio, cart version, actual reply and confirmed basket. If eligible turns are rare, reassess the business case before integrating.

Use separate people to capture the caller’s objective and perceived emphasis. Preserve disagreement. A simulator may fail to produce the requested stress. A reviewer can assess whether a suggestion is reasonable, but cannot observe how the caller would have responded to a question that was never asked.

## Deadline sensitivity

The [request log](../results/p2-requests.csv) contains 20 successful calls and 14,260 reported input tokens, with a median of 705.5 ms and nearest-rank p95 of 986 ms. The Agreement slider joins the exact clip and run IDs to the archived responses. If a request exceeds the selected deadline, it substitutes the original text policy for that turn. Replay speed is excluded.

| Available time | Responses ready | Specific proposals retained | Exact scripted targets |
| --- | ---: | ---: | ---: |
| 500 ms | 0/20 | 0/6 | 4/20 |
| 750 ms | 11/20 | 3/6 | 7/20 |
| 1,000 ms | 19/20 | 6/6 | 10/20 |

If all 20 requests are additive and uncapped, the wait totals 15.108 seconds. Six changed questions would need to save 2.518 seconds each downstream on average to break even on time alone. This scenario excludes turn detection, speech recognition, synthesis and concurrent work. It does not establish savings.

## Trial design

1. In shadow mode, filter eligible turns, validate the reviewed transcript and enumerate allowed changes. Use one Hume request with the five frozen questions. Combine the probabilities with the current order. Compare proposals with a concise text question that offers both valid changes.
2. In an authorized controlled trial, randomize by eligible order. Preserve the assigned policy throughout the call. Include timeouts and fallback cases. Match the voices and prompt style. If audio is unclear, state is stale or a result arrives late, use the existing safe fallback. Require fresh customer confirmation of the whole basket. A separate order service owns writes.
3. Measure the proportion of eligible orders resolved correctly after one follow-up with no further correction through checkout. Check intended versus final basket independently. Track wrong proposals, misaccepted suggestions, remakes, elapsed time, transfers and abandonment. Count unresolved orders and report missing outcome data. Compare by site, speaker, channel, noise and menu.
4. Set acceptable error and delay limits with the buyer before the trial. Estimate net value from the difference in observed cost per order, eligible volume and fixed integration cost. Include inference, rework and handling time once each. Keep the concise question if it performs as well at lower cost.

For scale, version the questions and rules, deduplicate compatible requests and cap concurrency. Track billed tokens, latency percentiles and error rates. Recheck low-risk cases at random to detect drift. Minimize retention. Process-local demo quotas would need a shared limiter across workers.
