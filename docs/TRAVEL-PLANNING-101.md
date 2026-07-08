# Travel Planning 101

This project is a learning-first Smart Travel Planning Agent. Its job is to turn a travel requirement into a structured plan, check that plan, and then render a readable Chinese itinerary. It is not a booking product.

## Core Idea

A normal chat answer can sound confident while hiding whether the itinerary is affordable, realistic, open, or aligned with the user's preferences. This project splits the work into two responsibilities:

- Generation creates candidate plan content.
- Deterministic checks decide whether the plan passes required constraints.

That separation matters because the model should not certify its own work. The model can suggest a plan, but rule-based checks own pass/fail decisions.

## Current Slice

The current runnable flow supports a Chengdu demo scenario and two planning providers:

- `DemoPlanningProvider` returns a fixed structured plan for tests and local demos without credentials.
- `DeepSeekPlanningProvider` calls DeepSeek through its OpenAI-compatible chat completions API and parses the model's JSON into the same structured plan objects.

Free-text preferences are normalized into first-version preference tags before planning checks and rendering. For example, "想吃地道小吃，也想看历史文化" becomes "美食" and "历史文化".

The workflow can also attach external travel data through `AmapTravelDataProvider`. This provider collects city adcode, weather, activity POIs, restaurant POIs, hotel candidates, and distance estimates. Opening-hours data is treated carefully: if the provider does not return reliable hours, the workflow records an advisory data gap instead of claiming a hard pass or hard fail.

## Key Learning Point

The important beginner concept is the provider boundary. The workflow asks for a `PlanningProvider`, not "DeepSeek" directly. That lets the same workflow run with a fake provider in tests and a real provider when API credentials are available.

The same idea now applies to external travel data. The workflow asks for a `TravelDataProvider`, not "Amap" directly. That keeps the workflow readable and makes fake Amap responses easy to test.
