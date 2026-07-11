# Web Planning Console MVP PRD

Status: ready-for-agent

## Problem Statement

SmartTrip-Agent 已经能够在 CLI 中收集 Travel Requirement、调用真实规划和旅行数据 Provider、生成 Structured Travel Plan、执行确定性检查、自动修订，并诚实地区分成功计划与 Planning Failure。但 CLI 不适合让作品评审者或普通体验者快速理解和使用这条完整 Planning Workflow：输入不够直观、等待过程缺少清晰状态、长文本不便扫描，风险候选和检查结论也难以形成稳定的产品体验。

项目需要把现有 Agent 变成一个真实可运行的 Web Planning Console，而不是静态展示页面。Web Client 必须通过 Planning API 驱动现有 Python 工作流，默认使用 Real API Mode，并把成功、风险候选、服务错误和导出都作为一等产品状态。第一阶段以本地完整运行和单 Docker 服务构建为验收目标。

## Solution

构建一个 Single-Page Planning Workbench。用户在同一页面输入一个 Base-City Trip 的目的地城市、天数、人数、总预算、自然语言偏好和旅行节奏，点击一次“生成并核验计划”后等待一个 Synchronous Planning Run。Web Client 显示解释性的 Displayed Planning Stage，Planning API 调用现有 Planning Workflow，并通过专用 Planning Response 返回结构化行程、费用估算、检查摘要、风险标记、调整建议和服务器生成的 Markdown。

Web Client 使用 React、TypeScript 和 Vite。Planning API 使用 FastAPI，并只负责 HTTP 验证、运行配置、工作流调用、错误转换和 Web Contract 映射，不复制 LangGraph、Provider 或确定性检查逻辑。开发时 Vite 与 FastAPI 分开运行；构建后 FastAPI 同时提供 `/api` 和 React 静态资源。

Real API Mode 是默认且不会静默降级。Demo Mode 只能由开发者通过 Backend Runtime Configuration 显式选择。Planning Failure 是完成后的领域结果，以 HTTP 200 返回并强标记 Risky Candidate Plan；请求、配置、供应商、超时和未预期错误使用明确的 HTTP 错误响应。

## User Stories

1. As a portfolio demo user, I want to open one planning workbench, so that I can understand the product without navigating a marketing site.
2. As a traveler, I want to enter one concrete base city, so that weather, lodging area, and distance checks have an unambiguous center.
3. As a traveler, I want region-level destinations such as “西藏” or “云南” rejected with useful guidance, so that the Agent does not silently guess my base city.
4. As a traveler, I want to enter trip length, so that the itinerary contains the requested number of days.
5. As a traveler, I want to enter traveler count, so that the budget assumptions reflect the group size.
6. As a traveler, I want to enter one total RMB budget, so that the plan can be checked against a meaningful limit.
7. As a traveler, I want to describe preferences in natural Chinese, so that I do not need to learn the internal Preference Tag vocabulary.
8. As a traveler, I want the result to preserve my original preference text, so that my words are not erased by normalization.
9. As a traveler, I want to see interpreted Preference Tags, so that I understand how the Agent read my intent.
10. As a traveler, I want to choose relaxed, standard, or compact pace, so that activity density matches my expectation.
11. As a traveler, I want invalid or missing fields explained beside the form, so that I can fix the request before spending API calls.
12. As a traveler, I want the generate button to be the explicit confirmation action, so that an extra confirmation dialog does not interrupt the workbench flow.
13. As a traveler, I want only one active Planning Run, so that I cannot accidentally submit duplicate paid requests.
14. As a traveler, I want the submit action disabled while planning runs, so that the current request state is clear.
15. As a traveler, I want understandable planning-stage messages while waiting, so that a synchronous request does not look frozen.
16. As a traveler, I want displayed stages described as explanatory progress rather than exact backend trace events, so that the interface does not make false technical claims.
17. As a traveler, I want provider timeouts and failures explained clearly, so that I can distinguish a service problem from a bad itinerary.
18. As a traveler, I want failed requests to require manual retry, so that the system does not silently repeat paid external calls.
19. As a traveler, I want my entered requirement preserved after a service error, so that retrying does not require retyping everything.
20. As a traveler, I want a successful plan shown as structured daily cards, so that I can scan days and time blocks quickly.
21. As a traveler, I want morning, afternoon, and evening activities shown with rationale and optional meal suggestions, so that the plan is actionable.
22. As a traveler, I want arrival, hotel rest, luggage collection, transit, and return to remain visible activities, so that logistics are not lost.
23. As a traveler, I want later days collapsible without hiding that the full trip exists, so that a long plan remains readable.
24. As a traveler, I want a lodging area suggestion, so that I know where the Base-City Trip should be anchored.
25. As a traveler, I want budget categories and low-to-high totals, so that the estimate is explainable without claiming exact prices.
26. As a traveler, I want budget, preference, weather, distance, opening-hours, and pace findings presented consistently, so that I know what passed, failed, or remains advisory.
27. As a traveler, I want advisory findings visually distinct from blocking failures, so that uncertainty does not look like either certainty or disaster.
28. As a traveler, I want a Planning Failure to retain a useful candidate when available, so that the Agent's work is not discarded.
29. As a traveler, I want every Risky Candidate Plan strongly marked before the itinerary, so that I cannot mistake it for an accepted plan.
30. As a traveler, I want failed checks and manual adjustment suggestions shown with the risky candidate, so that I know what to change before rerunning.
31. As a traveler, I want to modify the Travel Requirement and rerun the complete workflow, so that any new plan is checked again.
32. As a traveler, I do not want to edit generated itinerary cards directly, so that the trust boundary remains clear.
33. As a traveler, I want to copy a concise result summary, so that I can share the important outcome quickly.
34. As a traveler, I want to download server-rendered Markdown, so that exported failure warnings and checks match the visible result.
35. As a traveler, I want the page to avoid specific hotel and restaurant candidate cards, so that unverified POIs are not presented as trusted recommendations.
36. As a project owner, I want provider mode and credentials configured only on the server, so that secrets never enter the browser.
37. As a project owner, I want Real API Mode to fail visibly instead of silently returning Demo data, so that the project's provenance remains honest.
38. As a project owner, I want Demo Mode explicitly configurable, so that deterministic offline demonstrations remain possible.
39. As a project reviewer, I want the Web Client to call the real Python Agent rather than replay static prototype data, so that the project demonstrates end-to-end integration.
40. As a developer, I want a stable Planning Request and Planning Response, so that internal workflow or Provider changes do not break the Web Client accidentally.
41. As a developer, I want Planning Failure returned as a normal domain response, so that the Web Client can render it without treating it as a network exception.
42. As a developer, I want one structured API error shape, so that configuration, provider, validation, timeout, and unexpected failures are handled predictably.
43. As a developer, I want automated tests to avoid real Provider calls, so that the test suite is deterministic and free to run.
44. As a developer, I want an explicit real API smoke path, so that Provider wiring can be verified deliberately.
45. As a project owner, I want the built Web Client and Planning API to run from one Docker service, so that the complete project has one startup and one origin.

## Implementation Decisions

- The Web Client uses React, TypeScript, and Vite.
- The Planning API uses FastAPI and invokes the existing Planning Workflow through its public application seam.
- The Web Client and Planning API have a dedicated Web Contract rather than exposing internal workflow dataclasses.
- The primary endpoint is `POST /api/plans`.
- Planning Request includes destination, days, travelers, budget, natural-language preference text, and pace.
- Planning Response includes status, confirmed requirement data, original preference text, interpreted Preference Tags, Structured Travel Plan data, lodging area, Cost Estimate, Check Summary, revision count, risky-candidate flag, manual adjustment suggestions, and server-rendered Markdown.
- Planning Response excludes raw model output, prompts, LangGraph state, Provider names, secrets, full Amap responses, raw POI lists, and specific hotel or restaurant candidates.
- Planning Failure returns HTTP 200 with `planning_failure` status and risky-candidate information.
- Invalid requests use 422. Provider failures, unavailable configuration, timeouts, and unexpected failures use a stable API error body and appropriate non-200 status.
- Real API Mode is the default. Demo Mode is enabled only through explicit server configuration and is never selected automatically after a real failure.
- The first travel shape is a Base-City Trip with reasonable nearby same-day outings. Region-level input requires a concrete city.
- The generate action is the requirement confirmation. No extra confirmation modal is added.
- One browser workbench permits one active Synchronous Planning Run. Repeat submit is disabled, cancellation is not promised, and retry is manual.
- Displayed Planning Stages are explanatory front-end waiting states, not live LangGraph traces.
- Results use structured itinerary cards as the primary presentation and Markdown as a secondary export.
- Successful and risky-candidate result states share a structural layout but use clearly different status treatment.
- Requirement Rerun is the only plan-change path in the first version.
- Development uses separate Vite and FastAPI processes with an `/api` proxy.
- Built deployment serves compiled React assets and the Planning API from FastAPI on one origin.
- The first deployment artifact is one Docker image.
- The approved high-fidelity single-file prototype is the visual reference, with product behavior taking precedence where static sample interactions differ from the API contract.

## Testing Decisions

- Tests assert external behavior rather than React component internals, FastAPI helper functions, or LangGraph implementation details.
- The highest backend seam is `POST /api/plans`: submit a Planning Request and assert the complete Planning Response or stable API error.
- Planning API tests inject fake planning and travel-data Providers so success, risky candidate, configuration error, Provider error, and validation behavior remain deterministic.
- Existing workflow and renderer tests remain the source of truth for generation/check behavior and Markdown semantics.
- Web Client component tests use Vitest and Testing Library to cover validation, running, success, risky-candidate, service-error, manual-retry, and export behavior.
- Browser end-to-end tests use Playwright against an explicitly configured Demo Mode and cover at least one successful plan and one planning-failure/risky-candidate plan.
- Real DeepSeek and Amap calls are excluded from default tests and CI.
- A separate explicit smoke command verifies the Real API Mode wiring when credentials are present.
- Responsive verification covers desktop and mobile widths and checks for overflow, overlapping text, inaccessible controls, and unreadable long content.
- The Docker acceptance test verifies that one container serves both the page and Planning API.

## Out of Scope

- Multi-Base Trip planning, regional segmentation, transfer days, or the long-trip day threshold.
- Direct editing of generated itinerary cards.
- Planning Run cancellation, background jobs, SSE, WebSockets, or exact live LangGraph progress events.
- Automatic request retry.
- Database persistence, plan IDs, history, accounts, login, or multi-user collaboration.
- Anonymous public deployment, rate limiting, quotas, CAPTCHA, or abuse protection.
- Specific hotel or restaurant recommendation cards and raw POI presentation.
- Booking, payment, checkout, reservation, inventory, order management, or purchase redirects.
- Provider selection, runtime-mode controls, model settings, base URLs, or secret entry in the Web Client.
- International travel, multi-country planning, or non-RMB budget behavior.
- Turn-by-turn navigation or transport booking.
- Independent frontend and backend production scaling.
- Native mobile applications.

## Further Notes

- The product vocabulary and constraints are defined in the Travel Planning context and accepted ADRs.
- The old CLI remains a supported learning and diagnostic surface; the Web Client wraps the same workflow rather than replacing it.
- The prototype is an Interface Prototype, not production code. It should guide visual hierarchy, responsive behavior, and state vocabulary without becoming an alternative data source.
- Multi-Base Trips are recorded second-phase scope: each regional base should normally be used for two to four consecutive nights before transfer. The exact long-trip threshold is intentionally deferred.
- Public deployment must not happen merely because a Docker image exists; unrestricted real API access requires a separate security and operations milestone.
