# Travel Planning 101

This project is a learning-first Smart Travel Planning Agent. Its job is to turn a travel requirement into a structured plan, check that plan, and then render a readable Chinese itinerary. It is not a booking product.

## Core Idea

A normal chat answer can sound confident while hiding whether the itinerary is affordable, realistic, open, or aligned with the user's preferences. This project splits the work into two responsibilities:

- Generation creates candidate plan content.
- Deterministic checks decide whether the plan passes required constraints.

That separation matters because the model should not certify its own work. The model can suggest a plan, but rule-based checks own pass/fail decisions.

## Current Slice

The current runnable flow supports Chengdu, Shanghai, and intentionally difficult demo scenarios, plus two planning providers:

- `DemoPlanningProvider` returns fixed structured plans for tests and local demos without credentials.
- `DeepSeekPlanningProvider` calls DeepSeek through its OpenAI-compatible chat completions API and parses the model's JSON into the same structured plan objects.

Free-text preferences are normalized into project preference tags before planning checks and rendering. For example, "想吃地道小吃，也想看历史文化" becomes "美食" and "历史文化". When the active planning provider can interpret preferences, such as `DeepSeekPlanningProvider`, the workflow asks the model to map the user's natural wording to the supported tag list. Code still validates those tags and falls back to keyword rules when model interpretation fails. The workflow then inspects planned activities to see whether those tags are actually represented; weak preference coverage is shown as advisory instead of pretending the match is perfect.

The workflow can also attach external travel data through `AmapTravelDataProvider`. This provider collects city adcode, weather, activity POIs, restaurant POIs, hotel candidates, and distance estimates. It now filters out non-POI itinerary actions such as arrival, return, hotel rest, and transit before building the activity POI distance chain. Opening-hours data is treated carefully: if the provider does not return reliable hours, the workflow records an advisory data gap instead of claiming a hard pass or hard fail.

Budget is now the first real deterministic check. The model may estimate category ranges such as lodging, meals, tickets, local transport, and buffer, but code decides whether the total range passes the user's budget. If the low end of the estimate already exceeds the budget, the workflow asks the provider to revise the plan up to three times.

Weather, distance, and opening-hours data now affect the workflow too. Weather is graded by risk: medium/heavy rain, thunder, snow, dust, hail, or high temperature can block outdoor activities, while light rain or showers become advisory backup guidance instead of automatic failure. Unreasonable activity-to-activity distance can block a plan, but distances involving arrival, return, hotel rest, or transit endpoints are ignored because those are not attraction-to-attraction moves. Confirmed closures can block a planned activity. Missing opening-hours data stays advisory because the agent should be honest about uncertainty instead of pretending the check is certain.

The CLI can now collect missing travel requirements before planning. This is called a clarification turn: the agent asks for key missing information such as destination, trip length, traveler count, budget, preferences, and pace instead of generating a vague plan.

For custom trips, the CLI now shows a requirement confirmation page before provider setup. This lets the user catch terminal input mistakes before DeepSeek or Amap is initialized, which protects real API calls from accidental bad input.

The confirmation page shows both the raw preference text and a rule-based initial preference recognition. Provider-backed model interpretation happens later inside the workflow, after confirmation, because provider setup is intentionally kept behind the user's final approval.

The workflow also has an explicit planning-failure path. If blocking failures remain after three revision attempts, the result becomes `planning_failure`, keeps the last candidate plan only as a clearly marked risky candidate, and shows manual adjustment suggestions.

The orchestration is now modeled as a LangGraph state graph. Each major workflow state has a named node: normalize requirement, generate plan, run checks, collect travel data, revise, and finalize.

## Key Learning Point

The important beginner concept is the provider boundary. The workflow asks for a `PlanningProvider`, not "DeepSeek" directly. That lets the same workflow run with a fake provider in tests and a real provider when API credentials are available.

The same idea now applies to external travel data. The workflow asks for a `TravelDataProvider`, not "Amap" directly. That keeps the workflow readable and makes fake Amap responses easy to test.

The budget revision loop shows why agent workflows need state, not just one prompt. The first model answer can be useful but too expensive; the workflow checks it, feeds the failed constraint back into the provider, and then checks the revised structure again.

The same revision loop now applies to external data failures. The model can propose a new plan, but code re-checks the new plan against budget and external data before it becomes user-facing.

LangGraph does not replace the provider boundary or deterministic checks. It makes the state transitions visible, while the same Python functions still own generation, data collection, checking, and rendering responsibilities.

Preference interpretation is a good example of mixing model judgment with code guardrails. The model is better at seeing that "路途中的美景" means nature/scenery, but code still owns the allowed vocabulary, de-duplication, and fallback behavior.

Clarification turns happen before generation. They are different from revision attempts: clarification collects missing user intent, while revision changes a candidate plan after checks fail.

Confirmation is a guardrail between clarification and generation. It does not change the plan; it gives the user one last chance to verify the requirement before the system spends provider calls.

Planning failure is different from a crash. A crash means the program could not continue; `planning_failure` means the program finished honestly and found that the candidate plan still violates required constraints.

External data checks need product judgment. The Tibet test run showed why: "抵达拉萨" is a sensible first activity, but it should not be searched as a scenic POI for distance checking; "阵雨" should warn the traveler to keep backup plans, but it should not automatically invalidate every low-exposure outdoor stop.
