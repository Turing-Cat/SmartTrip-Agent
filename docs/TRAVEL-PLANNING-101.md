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
- `DemoTravelDataProvider` attaches fixed Chengdu and Shanghai Major Place coordinates in explicit Demo Mode, so the complete Planning API-to-SVG path is deterministic without pretending to use live Amap data.
- `DeepSeekPlanningProvider` calls DeepSeek through its OpenAI-compatible chat completions API and parses the model's JSON into the same structured plan objects. If a response is valid JSON but does not fit the plan contract, it gets one structure-only repair attempt before the usual checks; it never switches to Demo data.

Free-text preferences are normalized into project preference tags before planning checks and rendering. For example, "想吃地道小吃，也想看历史文化" becomes "美食" and "历史文化". When the active planning provider can interpret preferences, such as `DeepSeekPlanningProvider`, the workflow asks the model to map the user's natural wording to the supported tag list. Code still validates those tags and falls back to keyword rules when model interpretation fails. The workflow then inspects planned activities to see whether those tags are actually represented; weak preference coverage is shown as advisory instead of pretending the match is perfect.

The workflow collects source-linked destination and weather evidence through `TavilyWebTravelIntelligence`, then attaches geographic facts through `AmapTravelDataProvider`. Amap collects city adcode, activity POIs, restaurant POIs, hotel candidates, optional consumption/rating evidence, and distance estimates. Specific businesses still are not booking offers, and opening-hours gaps remain advisory. Non-POI itinerary actions such as arrival, return, hotel rest, and transit are filtered before POI searches.

Budget is now the first real deterministic check. The model may estimate category ranges such as lodging, meals, tickets, local transport, and buffer, but code decides whether the total range passes the user's budget. If the low end of the estimate already exceeds the budget, the workflow asks the provider to revise the plan up to three times.

Weather, distance, and opening-hours data now affect the workflow too. Weather is graded by risk: medium/heavy rain, thunder, snow, dust, hail, or high temperature can block outdoor activities, while light rain or showers become advisory backup guidance instead of automatic failure. Unreasonable activity-to-activity distance can block a plan, but distances involving arrival, return, hotel rest, or transit endpoints are ignored because those are not attraction-to-attraction moves. Confirmed closures can block a planned activity. Missing opening-hours data stays advisory because the agent should be honest about uncertainty instead of pretending the check is certain.

The CLI can now collect missing travel requirements before planning. This is called a clarification turn: the agent asks for key missing information such as destination, trip length, traveler count, budget, preferences, and pace instead of generating a vague plan.

For custom trips, the CLI now shows a requirement confirmation page before provider setup. This lets the user catch terminal input mistakes before DeepSeek or Amap is initialized, which protects real API calls from accidental bad input.

The confirmation page shows both the raw preference text and a rule-based initial preference recognition. Provider-backed model interpretation happens later inside the workflow, after confirmation, because provider setup is intentionally kept behind the user's final approval.

The workflow also has an explicit planning-failure path. If blocking failures remain after three revision attempts, the result becomes `planning_failure`, keeps the last candidate plan only as a clearly marked risky candidate, and shows manual adjustment suggestions.

In the Web Client, a planning failure is not shown as a successful itinerary or as a server crash. A prominent "风险候选计划" banner appears before the candidate content, failed checks remain visible, and the related adjustment suggestions explain what to change. The traveler cannot edit generated cards because that would bypass checking; they edit the original requirement and submit a new, fully checked run instead.

The orchestration is now modeled as a LangGraph state graph. Each major workflow state has a named node: normalize requirement, generate plan, run checks, collect travel data, revise, and finalize.

The first Web Planning Console now defaults to Real API Mode. A React form sends a Planning Request to `POST /api/plans`; FastAPI validates and translates HTTP data, then asks the shared backend runtime to execute one Planning Run. That runtime reads server-side configuration, constructs the DeepSeek and Amap adapters for Real Mode or deterministic adapters for Demo Mode, and invokes the same Planning Workflow used by the CLI. FastAPI maps the result into a dedicated Planning Response. The response preserves the original preference text and the interpreted tags, then returns structured days and time blocks, lodging area, cost ranges, check summary, and server-rendered Markdown. The browser reads structured data as the main interface and can render the same checked response as a Visual Itinerary PDF; Markdown remains a secondary text download. Real Mode never falls back to Demo fixtures after a missing key, provider failure, or timeout. While a synchronous run is waiting, the page shows explanatory planning stages, but these are not claimed to be exact live LangGraph events.

All Python code now lives under one top-level `backend` package. Inside it, `agent`, `api`, `cli`, `domain`, `integrations`, and `runtime` are peer modules. This is an ownership map rather than six separate deployments: the Agent is a backend module, FastAPI and CLI are interaction modules, integrations contain DeepSeek/Amap adapters, and runtime assembles one Planning Run. Keeping these responsibilities explicit prevents HTTP concerns from leaking into LangGraph while giving both entry points one place to reuse configuration and failure behavior.

The backend and Agent now emit lifecycle logs for debugging. A planning run records its input summary, requirement normalization, plan generation, checks, optional Amap collection, revisions, final status, Agent-stage durations, and elapsed failure path. The API records request acceptance, validation rejection, configuration/provider/timeout errors, and completion. Set `SMARTTRIP_LOG_LEVEL=DEBUG` when investigating provider behavior. Logs deliberately exclude credentials, authorization headers, full preference text, prompts, and raw provider responses.

## Planning Scope

The first Web Planning Console phase supports a Base-City Trip. The traveler stays in one base city, combines city activities with reasonable nearby outings, and returns to the same lodging base each day. The current data model represents this explicitly as one Stay Segment containing one Travel Anchor, one Lodging Base, and its Travel Days; the travel-data flow still collects one city-centered bundle.

The Web Planning API makes that boundary explicit before planning starts. It accepts a concrete city such as "拉萨" but rejects a region-level input such as "西藏" with a correction message. Required values, positive day/traveler/budget numbers, pace vocabulary, and nonblank text are also validated at the API boundary. The browser mirrors the basic required and numeric rules for quick feedback, but the API remains the final authority because a caller can bypass the page. When validation fails, the page keeps the entered requirement so the traveler can correct only the problematic part and submit again.

Development and deployment intentionally use different shapes. During development, Vite and FastAPI run separately so the browser gets fast frontend feedback through an `/api` proxy. In a built deployment, FastAPI serves the compiled React files and `/api` from one origin. The Docker image performs the frontend build first, then contains only the compiled files and Python service. Demo versus Real Mode stays a server-side runtime choice; credentials are supplied as runtime environment variables, never bundled into the browser.

Longer travel will be added as a second-phase Multi-Base Trip. The trip will be divided into regional stays, with one base city used for two to four consecutive nights before moving to the next region. That future capability requires explicit regional segments, transfer days, per-region weather and place data, and checks that understand overnight movement. It is recorded product scope, but it is not part of the first front-end/back-end integration.

Long-distance movement between regions is therefore deferred rather than judged by the current route rule. A future lodging-base change must appear as an explicit Transfer Day in a Multi-Base Trip; it must not be hidden inside an ordinary sightseeing day. New date-aware and experience-anchored interfaces should leave room for multiple regional stays later without implementing their generation or checks in the current slice.

The Stay Segment foundation is now implemented. A Structured Travel Plan owns an ordered Stay Segment list, and a Stay Segment owns one Travel Anchor, one Lodging Base, and its consecutive Travel Days. The current workflow validates that every plan has exactly one segment; allowing multiple segments and Transfer Days remains future work.

## Agreed Next Slice: Date-Aware Planning

This capability is agreed but not implemented yet. A travel requirement will add a required Trip Start Date, meaning the calendar date on which Day 1 activities begin at the destination, plus optional morning, afternoon, or evening Arrival and Departure Windows. The start date and trip length derive an inclusive Travel Date Range; the full range must remain between today and the next 30 calendar days.

The Arrival Window limits how much can be planned after arrival on Day 1. The Departure Window limits the final day and preserves time for luggage and station or airport travel. When either window is omitted, the relevant boundary day stays light, local, and easy to cancel, and the missing timing remains advisory rather than becoming a fabricated schedule or a planning failure.

The 30-day Near-Term Planning Horizon is not a promise of 30 days of accurate weather. The workflow will use seasonal suitability to help generate date-appropriate activities, but a deterministic Weather Check may judge only dates for which the active provider returns date-matched forecasts. Other dates remain advisory and tell the traveler to rerun planning closer to departure instead of treating current weather or seasonal knowledge as an actual forecast.

Weather collection is a mandatory workflow-owned step rather than an optional model tool call. Once the Travel Anchor and Travel Date Range are normalized, LangGraph requests the available Amap forecast before candidate generation and gives both date-matched forecasts and coverage gaps to the model. Route lookup remains post-generation because Route-Critical Legs do not exist until the candidate itinerary identifies its places and long-distance intent.

## Agreed Next Slice: Experience-Anchored Planning

This capability is also agreed but not implemented yet. A valid Travel Anchor may be either a concrete city such as Chengdu or a specific scenic area such as Sayram Lake. A city anchor normally shares its Lodging Base; a scenic-area anchor lets the workflow derive a practical nearby Lodging Base and organize related experiences around the anchor.

This expands the current Web API boundary, which still accepts only a concrete base city. It is needed because real trips may be organized around a lake, mountain, scenic road, or cultural site rather than an administrative city. Distance logic must therefore understand the anchor, lodging base, and meaningful route before judging whether movement is unreasonable.

The previous implementation flattened found POIs into one chain and failed checked pairs over 15 kilometers. The replacement is a Daily Route Feasibility Check. It distinguishes ordinary Transfer Legs from Experience Movement such as scenic cycling, hiking, or driving a landscape route, then reasons about travel time, activity duration, route continuity, daily load, and return to the Lodging Base. A long but intentional experience is not automatically an unreasonable transfer.

The traveler will not be required to select allowed local transport modes as structured input. Choosing a workable route remains part of planning rather than a prerequisite the traveler must solve first. The route check must still judge whether the resulting arrangement is credible; any transport limitation the traveler voluntarily includes in natural-language preferences remains a real constraint.

Travel-time estimates primarily support internal checking; the user-facing itinerary remains organized by morning, afternoon, and evening and does not assign a fabricated duration to every activity. A long but feasible route produces a visible Route Burden Advisory, while only a route that cannot credibly fit the day or return to its Lodging Base becomes a blocking failure. Key long transfers may show an approximate travel time so the traveler understands the trade-off and can choose to spend longer at the main experience.

The current implementation replaces the fixed 15-kilometer rule with a Route Intelligence Tool backed by Amap route planning. The Tool returns route facts such as resolved endpoints, distance, estimated travel time, mode, and data availability; it does not judge the itinerary. LangGraph selects a bounded set of long-distance candidates, and verified over-four-hour evidence can ask the model to revise an implausible combination. Deterministic code keeps structural guardrails such as one Lodging Base per current Stay Segment, while missing route evidence is shown honestly as advisory rather than passed or failed.

The workflow calls this Tool selectively for Route-Critical Legs whose activity text contains explicit long-distance intent. Meals, hotel rest, luggage handling, ordinary urban movement, and movement inside one scenic area do not each require a route call. The Tool layer caches repeated origin/destination queries and place resolution, and enforces a configurable call budget; exhausting that budget creates an advisory data gap rather than silently treating unchecked routes as feasible.

The model supplies human-readable Place References with the current Travel Anchor or regional context; it never invents coordinates. The Tool resolves those references through Amap and continues only when the POI identity, address, coordinates, and administrative area form an unambiguous Resolved Place. Ambiguous or missing matches return a data gap that the model may refine with more context, but the Tool never silently trusts the first search result.

Route failures use existing product states. A provider-wide outage, invalid key, or timeout remains a clear service error. A verified Route-Critical Leg over four hours drives the normal revision loop and may finish as a strongly marked Risky Candidate Plan after the allowed attempts. Missing or ambiguous evidence remains advisory. No missing route result may be converted into a passed route check.

Route mode selection, POI identity, coordinates, provider calls, caching, retries, call budgets, and raw route alternatives remain Agent-internal. The Web Client shows no route detail for ordinary local movement. It exposes only a concise Route Burden Advisory when movement materially affects experience time, budget, or feasibility, including the approximate time assumption and any action the traveler should take.

The traveler-facing geographic overview is now an Itinerary Spatial Diagram rather than an interactive browser map. The Planning API selects at most nine Major Places, preserves their full names, Provider-backed coordinates, and global appearance order, and assigns each one a controlled Place Motif. The Web Client projects those facts into a static SVG titled “全程关键地点”; it never receives viewport-specific drawing coordinates from the backend.

The illustrated renderer now turns the same ordinary SVG DOM into a travel-booklet-style whole-trip overview for both the Web Client and Visual Itinerary PDF. Each Major Place uses one of six reusable category stamps rather than a unique attraction drawing. Coordinates pass through a monotonic nonlinear compression: north stays north and east stays east, but one distant place no longer squeezes nearby places into the same pixel. Labels try a fixed sequence of candidate positions, score overlaps against earlier labels and every node, and use a thin leader line back to the projected node. Because the algorithm has no randomness, the same Map Presentation always produces the same SVG.

Long names use at most two visible lines and may end in an ellipsis, while the full name remains in the SVG title, mobile number index, and daily itinerary card. A single resolved place is centered and has no connector. When no Major Place has reliable coordinates, the empty SVG becomes a designed Key Place List; missing place names are called out below the visual.

The finished Visual Itinerary PDF uses a short warm-paper cover followed immediately by the dominant whole-trip spatial diagram. Ink green carries headings, SmartTrip teal carries spatial/category cues, and restrained orange highlights the trip length and day numbers; this same language continues through cost/check summaries and daily cards. The export adds no attraction photos or one-off generated artwork, so every visual claim still comes from the checked Planning Response. The browser print dialog creates the PDF from this dedicated print layout, not from Markdown and not from a screenshot of the workbench.

The Planning API still derives a dedicated Map Presentation from Provider-backed POI evidence, but Map Presentation now expands to include controlled Place Motifs and enforces the nine-place capacity. Food, shopping, nightlife, lodging, and itinerary logistics remain in daily cards rather than becoming Major Places. The browser does not repeat POI search, classify names, or plan routes; raw Amap responses remain server-internal.

In the Web Client, the Itinerary Spatial Diagram is a stable full-width result band below the result heading and any Web Risk Banner. It is one static whole-trip overview with no day filters, pan, zoom, drag, or navigation interaction. The completed migration has removed the browser Amap component, JavaScript SDK loader, browser key, and security proxy; only backend Provider calls remain.

## Key Learning Point

### Tavily 负责“网上有什么证据”，高德负责“这个地点在哪里”

一次真实 Planning Run 现在先用 Tavily 做 Web Travel Intelligence。它会同时保留用户的原始偏好句子和代码归一化后的偏好标签，再用基准城市、年份和精确行程日期发出 5 个有上限的搜索：官方景点、偏好相关地点、本地体验、关闭/预约通知和天气预报。这样“想吃苍蝇馆子，不要网红店”不会被压缩成一个宽泛的“美食”标签。搜索结果必须保留标题、URL、摘要和获取时间；Tavily 的生成式 `answer` 不能单独成为事实。

这并不让 Tavily 变成地图。DeepSeek 可以参考候选景点与天气安排活动，但计划选中的地点仍由高德在限制城市范围后核对精确名称、地址和坐标；相似名称或返回城市不一致的 POI 会被舍弃，只有核实后的高德坐标能进入空间示意图和路线工具。天气也有更严格的规则：来源正文必须同时出现正确城市和确切日期，而且必须带有可解析、抓取时不超过 7 天的发布时间；同级可信来源冲突时该日期留空并显示 Weather Evidence Gap，绝不把“搜到了页面”写成“天气已通过”。

“内部有证据”不等于“结果页必须展示完整证据列表”。Tavily 来源仍参与生成、天气覆盖判断和核验，但当前旅行者页面只呈现最终行程与简洁的核验摘要，不再展示“来源可核对”面板。这个选择只改变信息层级，不删除后端来源数据，也不降低检查标准。

### 费用不是模型猜出的一个总数

`backend/domain/cost_estimation.py` 在每次高德数据采集后重新计算五类费用。住宿晚数是 `max(行程天数 - 1, 0)`，房间数按 2 人/间向上取整；有至少 3 个可用酒店消费样本时，使用过滤异常值后的中位参考价及其 80%–120% 区间，否则明确标为每间每晚 300–500 元的缺数回退。高德酒店消费字段只是参考信号，不是日期房价、库存或可预订报价。

餐饮同样要求至少 3 个有效餐厅人均消费样本，先过滤远离中位数的极端值，再按每人每天 2–3 餐和基准价 80%–120% 计算范围；缺数时使用每人每餐 35–80 元回退。门票活动和市内交通使用透明的人天政策，杂项是前四类小计的 8%–12%。每一类都返回 Calculation Basis、Evidence Source 和 Confidence，最后的总额由代码求和，DeepSeek 输出的费用不会参加权威预算检查。

### 为什么修订后要重新查高德，但不重复查 Tavily

目的地研究、行程日期和偏好在同一次 Planning Run 中没有变化，所以 Tavily 结果缓存并复用。修订可能改变住宿区域和活动地点，因此高德 POI、消费样本、坐标和路线事实必须重新收集，Cost Estimate 也必须重新计算。这个顺序让预算失败真的能通过改变计划被修正，而不是拿旧酒店价格检查新住宿区域。

### 近期日期与首尾日

一次旅行计划不仅有目的地和天数，还必须有“第 1 天实际开始活动的日期”。它不是从家出发的时刻；夜间火车或飞机到达后，真正的 Day 1 仍以在目的地开始活动的日期计算。当前版本只接受今天起未来 30 个自然日内、且整段行程都不越界的日期。这样做不是限制旅行本身，而是避免系统把超出可验证范围的天气和行程说得过于确定。

抵达和离开时段是可选信息，统一使用“上午、下午、晚上”。填写后，首日会从抵达时段开始，并保留入住；末日会在离开时段预留退房、行李和返程。未填写不会让计划失败，但会提示这是一个保守假设：首尾日会优先采用本地、低强度、容易调整的内容。

代码把“用于核验的候选计划”和“用户看到的保守首尾日计划”分开。天气、距离等检查仍查看完整候选中的真实景点；最后呈现才写入抵达和返程活动。这避免了首尾日展示逻辑意外抹掉待检查景点的常见工程错误。

### 逐日天气覆盖

Tavily 会返回网页来源，而不是稳定的气象数据结构。因此系统在生成候选行程前搜索包含城市与精确行程日期的天气资料，再把可解析且不冲突的日期规范化为 Forecast Coverage：模型能依据已覆盖日期避开明显恶劣天气，但对未覆盖日期只能保守安排，不能把季节经验或无日期摘要写成已核验预报。

生成后，工作流再把每个 `TravelDay.calendar_date` 与同日期预报配对。只有每一天都有对应预报且没有冲突时，天气检查才是 `passed`；部分或没有覆盖是 `advisory`，暴雨等风险只会影响同一天的户外活动。这就是“事实覆盖范围”和“旅行计划范围”不能混为一谈的原因。

### 路线事实工具

路线工具的工作是向高德询问事实：两个有上下文的地点能否被唯一解析、驾车或公交大约多远和多久、是否有可安全展示的路线几何。它不会自行说“这个行程合理”或“应该打车”，因为这些判断还需要结合当天活动、景观体验和回到住宿地的代价。地点解析会优先使用唯一的上下文精确名称，并跨公交/驾车模式缓存结果，避免重复搜索同一地点。

地点名不唯一、没有结果、没有路线或调用额度耗尽时，工具返回数据缺口，而不是随意选择搜索结果。数据缺口只表示“没有足够证据”，默认展示为 advisory，不能反过来证明路线不合理。

### 路线审查

LangGraph 在候选行程和外部地点数据出现后，才进行路线审查。它不查询每一对城市景点，只从活动名称与理由中选择最多两个带有“跨区、单程、公里、车程、当天往返”等明确长途信号的关键段。餐饮、入住、行李、返程和普通市区相邻活动不会消耗路线工具额度。城市关键段先使用驾车时间估计；自然景区优先检查公交可达性，缺失时才以驾车时间作为明确假设。

路线时间较长但仍可接受时，结果是“路线负担提示”，让用户决定是否把更多时间留给这段体验；只有已取得路线证据且预计超过四小时，才触发既有的修订循环。地点歧义、无路线结果或工具额度耗尽保持 advisory。这样既替代了过去“超过 15 公里就失败”的僵硬规则，也避免把供应商数据缺口误判成行程失败。

### 行程地图

地图是行程卡片的增强视图，不是第二个规划系统。后端只选取全程中的主要景区、博物馆与自然地标，按整趟旅行的顺序整理成一份 Map Presentation。小吃街、商圈、餐厅和酒店休息等细节仍保留在行程卡片中，但不占用地图坐标额度。浏览器只渲染这份总览数据，不再次搜索 POI 或调用路线服务。

服务器继续使用 `AMAP_KEY` 调用高德 Web Service 来取得地点事实，但旅行者看到的主视图不依赖浏览器地图瓦片。后端只把格式有效、范围合理的 Provider 经纬度交给前端；缺少可靠坐标的地点会显示在遗漏说明中，绝不补造坐标。只有一个已解析地点时仍显示其编号、名称与类别，但不画连线；零个已解析地点时改为关键地点清单。无论哪种状态，完整活动都保留在每日行程卡片中。浏览器不再持有高德 Key、不加载高德 SDK，也没有同源安全代理。

地图的自然有机外观也不改变这条事实边界。雾绿底色、浅绿地形、植物标记、湖水灰绿节点和地点卡都只是阅读辅助；只有编号节点的位置来自 Provider 坐标，森林绿连线只表示行程出现顺序。网页和打印/PDF 使用同一个 SVG，因此两端看到的地点、顺序和视觉语法保持一致。

### 可视化行程册

网页工作台适合“填写、生成、修改需求”，PDF 行程册适合“出发前保存、旅途中翻看、转发给同行者”，所以两者共享同一份已核验数据，但不共享同一种排版。打印时表单和按钮会隐藏，短封面只负责说明目的地、天数、日期、人数和偏好；全程空间图紧随其后并成为首要视觉，费用、核验、偏好和每日早中晚安排继续完整保留。

这不是把网页随手截成一张长图，也不是把 Markdown 换一个文件后缀。`@media print` 明确控制 A4 和窄屏打印排版，SVG 会保持矢量清晰度，移动版还会显示“编号—完整地点名”索引。点击“导出 PDF”时，网页会短暂把标题改成诸如“成都4日旅行计划”的具体计划名，因此浏览器会建议同名 PDF，而不是固定站点名。视觉测试覆盖正常、风险候选、遗漏坐标、零地点、单地点和九地点压力数据，防止长行程只在普通样例里看起来正常。

### 目的地知识不是现成行程

规划 Agent 需要先知道“这个地方有什么值得理解”，再结合天数、日期、兴趣和交通把内容编进行程。目的地知识因此应覆盖当地真正突出的风景、历史建筑、文化传统、饮食、街区和手作，而不是预先写成几天几夜路线，也不要求每个地方都按相同类别凑数。例如新疆要分别检查阿勒泰、伊犁、南疆西部、库车—阿克苏、和田、巴州和东疆，不能让乌鲁木齐与一篇北疆环线代表全区；西藏则要按拉萨、林芝、山南、日喀则、阿里和藏北等地域检查覆盖。独库公路、G318、G219 只作为发现沿线单点的走廊，不能用一篇公路路书代替沿线所有地方。

小红书等游客内容适合发现现场感受和用户真正关心的问题，但点赞量不是可信度。历史、文保、非遗和行政范围要接官方来源；营业、票价、道路、天气与店铺要进入实时核验层；危险进入方式、AI 幻觉、医疗功效和明显推广则应隔离。正式样例见 `data/knowledge/05-新疆目的地特色知识库.md` 与 `data/knowledge/06-西藏目的地特色知识库.md`。

美食也要做地域审计，不能用“大盘鸡、烤肉、抓饭”三项代表整个新疆。实际补库时，喀什的馕、鸽子和茶馆，阿勒泰的乳品早餐，库车的大馕与小白杏，塔城的烘焙和果酱乳品，尉犁的立式烤鱼，以及哈密地区的羊肉焖饼，分别形成不同的召回入口。同一种食物可以跨地域存在；只有资料能说明具体做法、环境或当地组合时，才写成地方特色。

### RAG 的离线入库与在线检索

RAG 不是把整个 `data/knowledge/` 直接塞进一次模型请求。离线入库先把每个 Markdown 二级标题变成一个 Destination Knowledge Chunk，排除“来源”“淘汰材料”和仅供继续研究的线索，再由 ModelScope 上的 `Qwen/Qwen3-Embedding-0.6B` 生成 1024 维向量并写入 Qdrant。schema 2 Payload 同时保存规范化的 `region_key`、来源、审核状态和原文；向量只负责在地理合格的候选中寻找语义相近内容，不能代替这些可审计事实。

容器化后，浏览器请求先到 Nginx 前端容器，`/api` 再通过 Compose 内部网络进入 FastAPI 后端容器。Qdrant 是独立数据库服务；SQLite 则不同，它只是记录“哪份源文档何时成功入库”的单个文件，因此挂载 `data/runtime/` 给后端和入库工具即可，不需要为了看起来完整而启动一个空壳 SQLite 服务。向量卷和 SQLite 文件都在容器生命周期之外，重建应用镜像不会重置知识状态。基础镜像仓库属于外部网络依赖：一次连接超时不说明业务代码损坏，因此一键启动脚本会有限重试，连续失败才要求检查 Docker 网络或代理。

Qdrant 与 Embedding Model 解决不同问题：Embedding Model 把文本转换成数字向量，Qdrant 保存向量和 metadata 并执行相似度检索。Real API Mode 先让高德把 Travel Anchor 解析成省级 `region_key`，再用 Payload count 判断本地知识是否覆盖该地区；没有覆盖时不请求 Embedding 或知识相关性 LLM。存在覆盖时，Qdrant 只从相同地区且 `agent_reviewed` 的记录中返回 Top-K，DeepSeek 再剔除同省其他城市或不符合本次 User Preference 的资料。LLM 判断失败采用 fail-closed，候选不会进入 Planning Context。

知识分支与 Tavily Web Travel Intelligence 在需求归一化后并行执行，随后由 `prepare_planning_context` 汇合。检索只在首次生成前发生；Plan Revision 复用同一份 Planning Context，不重复支付 Embedding、Qdrant 和相关性判断成本。Tavily 继续核验天气与访问通知，高德继续核验地点、道路和消费参考；RAG 不能证明这些实时事实。

“知识内容”和“入库状态”也要分开。每个 Qdrant Payload 只保存它自己的 Chunk 内容与来源路径；整份 Markdown 的 SHA-256、最后成功入库时间和预期 Chunk 数集中保存在本地 SQLite manifest。检查状态时同时比较 Markdown hash、SQLite 记录和 Qdrant 实际点数，才能区分“已经入库”“源文件后来修改过”和“向量数量不完整”。

### 自然有机界面与日期防线

工作台采用偏向自然的有机视觉：页面外壳继续使用暖沙色和纸张色，生成后的计划与地图则改用雾绿白、嫩叶绿和湖水灰绿，避免大面积暖底与半透明绿色叠加后显得发黄。森林绿表达主要操作、路线和已核验状态；陶土色只保留在风险与餐饮等小面积提示中。叶片品牌标、层叠山形、植物纹理与不规则圆角都来自“向自然出发”的旅行语境，而不是只做装饰。成功结果、风险候选和 A4 PDF 共用同一套春季山野地图语法；打印时封面、空间图、摘要和每日计划卡仍保持清晰层级。

旅行日期有两层防线。日期控件的 `min` 让日历无法正常选中过去日期，提交逻辑还会按用户本地日期再次比较并给出中文错误；因此即使浏览器原生提示不同，过去日期也不会到达 API。后端继续负责“未来 30 天且整段行程不越界”的权威规则。前端校验让错误更早、更易改，后端校验才是不可绕过的业务边界。

### 给第一次接触项目的人看的 Agent 讲解页

旅行工作台回答“我怎样生成一份计划”，独立的 `docs/agent-guide/index.html` 则回答“这个 Agent 到底怎样工作”。它是原生 HTML/CSS/JavaScript 文档，不依赖 React、API 或 Docker；讲解页先区分旅行者、Web/API、LangGraph、RAG、Tavily/DeepSeek/高德和最终结果的职责，再用十三个真实节点画出共享 State 的变化。选择节点时看到的“读取”和“写回”不是模拟运行日志，而是该节点在 `PlanningWorkflowState` 上的静态契约；真实运行目前仍通过一个同步 API 请求完成。

这份页面还必须解释设计理由和未完成边界。模型负责提出结构化候选和复核省内知识相关性，代码负责地区硬过滤与可计算约束，外部 Provider 负责地点与天气事实；检查失败最多修订三次，之后诚实返回风险候选。目前只支持一个住宿基地、本地 RAG 只覆盖新疆和西藏样例、路线不是导航级、外部数据可能缺失，并且公开互联网部署的成本与滥用防护仍待完成。把这些问题与已完成能力放在同一页面，是为了让“能演示”不被误读成“已经是商业产品”。

The important beginner concept is the provider boundary. The workflow asks for a `PlanningProvider`, not "DeepSeek" directly. That lets the same workflow run with a fake provider in tests and a real provider when API credentials are available.

The same idea now applies to external travel data. The workflow asks for a `TravelDataProvider`, not "Amap" directly. That keeps the workflow readable and makes fake Amap responses easy to test.

The budget revision loop shows why agent workflows need state, not just one prompt. The first model answer can be useful but too expensive; the workflow checks it, feeds the failed constraint back into the provider, and then checks the revised structure again.

The same revision loop now applies to external data failures. The model can propose a new plan, but code re-checks the new plan against budget and external data before it becomes user-facing.

LangGraph does not replace the provider boundary or deterministic checks. It makes the state transitions visible, while the same Python functions still own generation, data collection, checking, and rendering responsibilities.

Preference interpretation is a good example of mixing model judgment with code guardrails. The model is better at seeing that "路途中的美景" means nature/scenery, but code still owns the allowed vocabulary, de-duplication, and fallback behavior.

Clarification turns happen before generation. They are different from revision attempts: clarification collects missing user intent, while revision changes a candidate plan after checks fail.

Confirmation is a guardrail between clarification and generation. It does not change the plan; it gives the user one last chance to verify the requirement before the system spends provider calls.

The Web Client uses a different confirmation gesture from the CLI: submitting the visible requirement form is the confirmation. The Planning API is an adapter around the existing workflow, not another place to implement generation or checks.

Planning failure is different from a crash. A crash means the program could not continue; `planning_failure` means the program finished honestly and found that the candidate plan still violates required constraints.

External data checks need product judgment. The Tibet test run showed why: "抵达拉萨" is a sensible first activity, but it should not be searched as a scenic POI for distance checking; "阵雨" should warn the traveler to keep backup plans, but it should not automatically invalidate every low-exposure outdoor stop.
