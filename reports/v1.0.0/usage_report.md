# Token usage and cost

Run: `creatives + full + eval-full`. Requests in the run: 500.
Source: the per-call usage log written by `code/llm.py`. Token counts are the `usage` values each provider
returned; output tokens include the model's thinking tokens (total minus prompt minus visible completion).
Cost is $0 on free-tier endpoints; where a provider reports a cost, that value is used.
Cache hits made no API call and are not counted in tokens or cost.

| Provider | Model | Calls | Cache hits | Input tokens | Output tokens | Total tokens | Cost (USD) |
|---|---|---:|---:|---:|---:|---:|---:|
| gemini | `gemini-3.5-flash-lite` | 100 | 0 | 445,370 | 41,033 | 486,403 | 0.0000 |
| gemini | `gemini-3.8-flash` | 14 | 0 | 288,055 | 57,338 | 345,393 | 0.0000 |
| gemini | `gemma-4-31b-it` | 519 | 5 | 1,214,774 | 308,142 | 1,522,916 | 0.0000 |
| **All** | | **633** | **5** | **1,948,199** | **406,513** | **2,354,712** | **0.0000** |

- Average tokens per request: 4,709 (input 3,896, output 813)
- Estimated total cost: $0.0000; per request: $0.000000
- Calls per request: 1.27

| Purpose | Calls |
|---|---:|
| creative-inspect | 13 |
| creative-inspect-repair | 1 |
| judge | 100 |
| plan | 500 |
| plan-repair | 17 |
| plan-repair-repair | 2 |
