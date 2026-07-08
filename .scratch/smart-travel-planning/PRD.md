# Smart Travel Planning Agent PRD

Status: ready-for-agent

## Problem Statement

旅行计划用户通常只知道自己想去哪、玩几天、几个人、预算、偏好和节奏，但很难把这些信息变成一份可信、可执行、且符合约束的旅行计划。普通大模型可以生成看起来完整的行程，但它容易忽略预算范围、天气、地点距离、营业时间、用户偏好和行程节奏，也很少明确说明哪些约束已经检查、哪些数据不确定。

本项目需要做一个用于简历和学习展示的 Smart Travel Planning Agent。它不是旅行交易产品，也不是 OTA。第一版目标是展示一个完整、可信的 planning workflow：收集关键 travel requirement，调用真实外部数据，生成 structured travel plan，运行 deterministic check，自动 revision attempt，并输出 user-facing travel plan、check summary 和可导出的 Markdown 计划。

## Solution

构建一个 CLI demo 形式的 Smart Travel Planning Agent，服务于中国国内 single-city trip。用户可以用自然语言告诉 agent 目的地、天数、人数、预算、偏好和节奏；如果关键需求缺失，agent 通过 clarification turn 补齐。随后 agent 使用 DeepSeek API 进行 generation step，生成 machine-readable 的 structured travel plan，再使用高德作为主要 external travel data 来源获取天气、POI、位置、距离等信息。

系统通过 deterministic check 评估预算、天气、营业时间、距离、偏好和节奏。blocking check failure 会触发最多 3 次 revision attempt；advisory check finding 会被展示给用户但不强制修改。最终输出中文 user-facing travel plan、check summary，并支持导出 Markdown。若 3 次 revision attempt 后仍不能通过 blocking check failure，系统可以输出 risky candidate plan，但必须明确标记未通过，并列出失败约束和人工调整建议。

第一版坚决不做 booking action，不包含登录、支付、订单、预订、库存、退款、购买跳转或任何 travel commerce workflow。酒店、餐厅、景点和活动只作为 reference recommendation。

## User Stories

1. As a traveler, I want to describe my trip in natural Chinese, so that I do not have to fill out a rigid form.
2. As a traveler, I want the agent to ask for missing destination information, so that it does not generate a vague plan.
3. As a traveler, I want the agent to ask for missing trip length, so that the plan fits the number of travel days.
4. As a traveler, I want the agent to ask for missing traveler count, so that cost estimate and lodging assumptions are reasonable.
5. As a traveler, I want the agent to ask for missing budget, so that the plan can be checked against my spending limit.
6. As a traveler, I want the agent to ask for missing preferences, so that the itinerary reflects what I care about.
7. As a traveler, I want the agent to ask for missing travel pace, so that the itinerary is not too rushed or too empty.
8. As a traveler, I want my free-text user preference to be normalized into preference tags, so that the agent can plan and explain consistently.
9. As a traveler who likes food, I want food-oriented activities and meal suggestions, so that the trip reflects my interests.
10. As a traveler who likes history and culture, I want historical or cultural activities, so that the plan is not generic.
11. As a traveler who likes nature, I want natural scenery options when appropriate, so that the plan matches my preference.
12. As a family traveler, I want family-friendly recommendations, so that the plan is suitable for children or older family members.
13. As a traveler who likes shopping, I want shopping-related activities where appropriate, so that my plan includes my preferred experience.
14. As a traveler who likes nightlife, I want evening options that fit that preference, so that the plan uses night time well.
15. As a traveler who wants local experience, I want less generic local recommendations, so that the itinerary feels grounded in the city.
16. As a traveler who wants to avoid influencer hotspots, I want the agent to avoid overly trendy places when possible, so that the itinerary better matches my taste.
17. As a traveler, I want to choose relaxed, standard, or compact travel pace, so that the density of activities matches my energy level.
18. As a traveler, I want each day split into morning, afternoon, and evening time blocks, so that the plan is easy to follow.
19. As a traveler, I want each time block to contain at most one main activity, so that the plan remains executable.
20. As a traveler, I want optional meal suggestions in time blocks, so that I have practical food ideas without turning the plan into a restaurant booking flow.
21. As a traveler, I want a lodging area recommendation, so that I know which part of the city is convenient for the trip.
22. As a traveler, I want 2-3 hotel candidates as reference recommendations, so that I have examples without relying on live room price or inventory.
23. As a traveler, I want budget categories and budget ranges, so that I understand the cost estimate without pretending every item has a precise price.
24. As a traveler, I want the whole trip checked against my total budget, so that I can see whether the plan is financially plausible.
25. As a traveler, I want the agent to revise over-budget plans, so that the final plan better fits my budget.
26. As a traveler, I want the agent to use real weather data, so that weather-incompatible activities can be moved or replaced.
27. As a traveler, I want rainy-day outdoor activities to be revised when weather data clearly shows a problem, so that the plan is more realistic.
28. As a traveler, I want the agent to check opening hours when reliable data is available, so that closed attractions or restaurants are not planned as if open.
29. As a traveler, I want missing opening-hours data to be shown as an advisory finding, so that uncertainty is visible instead of hidden.
30. As a traveler, I want the agent to check distance between activities, so that the itinerary does not require unreasonable movement across the city.
31. As a traveler, I want distance checks without turn-by-turn navigation, so that the demo stays focused on planning rather than route guidance.
32. As a traveler, I want the agent to check whether the plan matches my preference tags, so that recommendations are not random.
33. As a traveler, I want the agent to check whether the plan matches my selected travel pace, so that the day is not overloaded.
34. As a traveler, I want blocking check failures to trigger automatic revision attempts, so that the agent improves the plan without manual rewriting.
35. As a traveler, I want the agent to stop after at most 3 revision attempts, so that it does not loop forever.
36. As a traveler, I want planning failure to explain failed constraints, so that I know what must change manually.
37. As a traveler, I want the agent to show a risky candidate plan after failure when useful, so that I still have a starting point.
38. As a traveler, I want risky candidate plans clearly marked as not passing required checks, so that I do not mistake them for successful plans.
39. As a traveler, I want a concise check summary, so that I can see what was checked and what changed.
40. As a traveler, I want advisory findings included in the check summary, so that uncertain data is visible.
41. As a traveler, I want the final plan rendered in Chinese natural language, so that it is easy to read in the CLI.
42. As a traveler, I want the final plan exportable as Markdown, so that I can save or share the demo result.
43. As a project reviewer, I want to see a visible planning workflow, so that I can understand the agent's state transitions and retry behavior.
44. As a project reviewer, I want to see real external travel data used, so that the project is more credible than a static prompt demo.
45. As a project reviewer, I want LLM generation separated from deterministic checks, so that the agent does not simply self-certify its own output.
46. As a project owner, I want fixed demo scenarios, so that I can reliably demonstrate normal planning and automatic revision behavior.
47. As a project owner, I want a Chengdu demo scenario, so that the system can show food and history planning for a relaxed trip.
48. As a project owner, I want a Shanghai demo scenario, so that the system can show history, local experience, and standard pace planning.
49. As a project owner, I want one intentionally difficult scenario, so that the system can demonstrate revision after over-budget or weather-incompatible planning.
50. As a project owner, I want no booking, payment, login, order, or purchase redirect, so that the project remains a planning demo rather than travel commerce software.

## Implementation Decisions

- The first version is a demonstrable agent for resume and learning purposes, not a production travel product.
- The first interaction surface is a CLI demo.
- The first travel scope is domestic China trip planning.
- The first trip shape is single-city trip planning only.
- The agent should support multi-turn clarification for key missing requirements.
- Key missing requirements are destination, trip length, traveler count, budget, preferences, and pace.
- Travel pace has three first-version values: relaxed, standard, and compact.
- User preferences are accepted as natural language but normalized into preference tags.
- First-version preference tags are food, history and culture, nature, family-friendly, shopping, nightlife, local experience, and avoiding influencer hotspots.
- The planning workflow is modeled with LangGraph so requirement collection, generation, external data lookup, deterministic checks, revision attempts, success, and failure are explicit states.
- DeepSeek is the first-version LLM provider, used through an OpenAI-compatible API format.
- The LLM handles generation steps: requirement interpretation, preference normalization, initial plan generation, plan revision, and user-facing explanations.
- Deterministic checks handle pass/fail decisions for budget, weather, distance, opening-hours availability, retry limits, and final workflow state.
- The generated plan must first exist as a structured travel plan that checks can inspect reliably.
- The user-facing travel plan is rendered only after structured plan generation and checking.
- Each travel day is represented as morning, afternoon, and evening time blocks.
- Each time block contains at most one main activity and optional meal suggestions.
- City-transport routing is not included in the executable travel plan.
- Amap is the primary external travel data source for weather, POI discovery, location, and distance or route information.
- Opening-hours checks are best-effort. If reliable opening-hours data is unavailable, the system records an advisory check finding instead of treating the plan as definitely valid or invalid.
- Budget checking uses cost estimates, budget categories, and budget ranges rather than exact itemized prices.
- Budget categories include lodging, meals, tickets and activities, local transport buffer, and miscellaneous buffer.
- Lodging support includes lodging area recommendation and optional hotel candidates as reference recommendations.
- Hotel candidates are POI references, not live bookable offers.
- Blocking check failures include exceeding budget range, confirmed closure, weather-incompatible outdoor activity, unreasonable distance, and pace overload.
- Advisory check findings include uncertain weather, missing cost details, missing opening-hours data, and weak preference match.
- The workflow allows at most 3 revision attempts.
- If the plan still has blocking failures after 3 revision attempts, the workflow ends in planning failure.
- Planning failure may include a risky candidate plan, but it must be clearly marked as not passing required checks.
- The final CLI output includes a concise check summary rather than full internal workflow logs.
- The final result can be exported as Markdown.
- The product explicitly excludes booking actions and all travel commerce workflow.
- Reference recommendations may include hotels, restaurants, attractions, and activities, but they must not become purchase paths, booking paths, or commercial offers.
- First-version validation should use fixed demo scenarios instead of claiming arbitrary-city perfection.
- Demo scenarios should cover normal planning and automatic revision after check failures.

## Testing Decisions

- The highest-value test seam is the CLI-level planning workflow: provide a demo scenario input, run the complete workflow, and assert the visible user-facing outcome.
- Tests should focus on external behavior: clarification behavior, final status, structured plan shape, check summary, revision behavior, risky candidate marking, and Markdown export.
- Tests should avoid coupling to LangGraph internal node implementation details unless a node has a stable public contract.
- Deterministic checks should be tested directly because they own pass/fail decisions and should not depend on LLM wording.
- Generation steps should be tested through stable structured outputs using fake or recorded LLM responses where possible, so tests do not become flaky or expensive.
- External travel data should be tested through provider boundaries using fake Amap responses for success, missing data, and error cases.
- Budget tests should cover within-budget, over-budget, missing budget, missing cost estimate, and range-based estimates.
- Weather tests should cover clear weather, rain affecting outdoor activities, and uncertain or missing weather data.
- Opening-hours tests should cover confirmed open, confirmed closed, and unavailable opening-hours data.
- Distance tests should cover reasonable intra-city movement and unreasonable movement between time blocks.
- Pace tests should cover relaxed, standard, and compact activity density.
- Preference tests should cover free-text preference normalization and weak preference match as advisory.
- Revision tests should verify that blocking failures trigger revision attempts up to the limit.
- Failure tests should verify that the workflow stops after 3 revision attempts and clearly reports planning failure.
- Risky candidate tests should verify that a failed plan is never presented as successful.
- Export tests should verify that the Markdown output includes the travel plan and check summary.
- Demo scenario tests should include at least Chengdu, Shanghai, and one intentionally difficult scenario.

## Out of Scope

- Booking hotels, tickets, restaurants, transport, or activities.
- Payment, checkout, refunds, order management, merchant inventory, or purchase redirects.
- User login, accounts, long-term session history, or multi-user collaboration.
- Real-time hotel room price or inventory.
- Guaranteed exact itemized costs.
- Production-grade travel commerce workflow.
- Multi-city trip planning.
- International trip planning.
- Turn-by-turn navigation or city-transport routing.
- A web UI, mobile UI, or production UI.
- Full coverage of arbitrary Chinese cities.
- Multiple LLM provider abstraction in the first version.
- Multiple travel data providers in the first version unless Amap coverage blocks a required demo scenario.

## Further Notes

- The PRD follows the Travel Planning context glossary and the accepted ADRs for Amap, LangGraph, DeepSeek, structured plan output, LLM/check separation, and excluding commerce actions.
- The project should be presented as a planning and self-checking agent, not as an OTA or booking assistant.
- The agent should be honest about data availability gaps. Missing, stale, incomplete, or unavailable data should be surfaced rather than hidden.
- The first implementation should optimize for a credible end-to-end demo over broad production coverage.
- Suggested demo scenarios:
  - Chengdu, 4 days, 2 travelers, 6000 RMB budget, food plus history and culture, relaxed pace.
  - Shanghai, 3 days, 1 traveler, 3000 RMB budget, history and culture plus local experience, standard pace.
  - One deliberately difficult scenario with over-budget planning or rainy-day outdoor activity overload to demonstrate automatic revision.
