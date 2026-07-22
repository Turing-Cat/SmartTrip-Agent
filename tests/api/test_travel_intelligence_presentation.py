from datetime import date
import unittest

from backend.api.presenters import planning_response_from_result
from backend.domain.models import (
    Activity,
    CostEstimate,
    CostRange,
    DestinationRecommendation,
    SourceProvenance,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
    WeatherCoverage,
    WeatherEvidenceGap,
    WebTravelIntelligenceResult,
    WorkflowResult,
)


class TravelIntelligencePresentationTests(unittest.TestCase):
    def test_response_exposes_safe_sources_weather_gaps_and_cost_basis(self) -> None:
        source = SourceProvenance(
            title="成都文旅",
            url="https://cdwglj.chengdu.gov.cn/place",
            excerpt="宽窄巷子保留清代街巷格局。",
            retrieved_at="2026-07-31T00:00:00+00:00",
            relevance_score=0.99,
            source_type="official",
        )
        requirement = TravelRequirement("成都", 1, 1, 1000, ("历史文化",), "轻松", date(2026, 8, 1))
        plan = StructuredTravelPlan(
            (
                StaySegment(
                    "成都",
                    "春熙路",
                    (
                        TravelDay(
                            1,
                            "文化",
                            (TimeBlock("上午", Activity("宽窄巷子", "历史文化", "城市历史")),),
                            date(2026, 8, 1),
                        ),
                    ),
                ),
            ),
            "约 100-200 元",
            CostEstimate((CostRange("住宿", 0, 0, "0 晚 × 1 间", "policy_fallback", "fallback"),)),
        )
        intelligence = WebTravelIntelligenceResult(
            recommendations=(DestinationRecommendation("宽窄巷子", source.excerpt, (source,)),),
            weather_coverage=WeatherCoverage("成都", "web", "", ()),
            weather_gaps=(WeatherEvidenceGap(date(2026, 8, 1), "缺少精确日期天气来源。"),),
            query_count=5,
            elapsed_ms=123,
        )
        response = planning_response_from_result(
            WorkflowResult(requirement, plan, (), "success", web_intelligence=intelligence),
            "想看历史文化",
        )

        payload = response.model_dump()
        self.assertEqual(response.travel_intelligence.recommendations[0].sources[0].url, source.url)
        self.assertEqual(response.travel_intelligence.weather_gaps[0].forecast_date, date(2026, 8, 1))
        self.assertEqual(response.plan.cost_estimate.categories[0].calculation_basis, "0 晚 × 1 间")
        self.assertNotIn("relevance_score", str(payload))
        self.assertNotIn("query_count", str(payload))


if __name__ == "__main__":
    unittest.main()
