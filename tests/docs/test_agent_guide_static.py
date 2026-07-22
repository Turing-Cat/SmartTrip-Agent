from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "docs" / "agent-guide"


class StandaloneAgentGuideTests(unittest.TestCase):
    def test_guide_is_a_self_contained_html_css_javascript_page(self) -> None:
        html = (GUIDE / "index.html").read_text(encoding="utf-8")
        css = (GUIDE / "styles.css").read_text(encoding="utf-8")
        javascript = (GUIDE / "script.js").read_text(encoding="utf-8")

        self.assertIn('href="./styles.css"', html)
        self.assertIn('src="./script.js"', html)
        self.assertNotRegex(html, r'https?://')
        self.assertEqual(len(re.findall(r'data-node-id="[^"]+"', html)), 10)
        self.assertIn("5 分钟入门：先别看代码", html)
        self.assertIn("data-beginner-step", html)
        self.assertIn("LangGraph 怎样处理一次请求？", html)
        self.assertIn("为什么这样设计？", html)
        self.assertIn("当前设计还缺什么？", html)
        self.assertIn("静态架构说明", html)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("beginner-section", css)
        self.assertIn("nodeContracts", javascript)
        self.assertIn("beginnerSteps", javascript)
        self.assertIn("addEventListener", javascript)

    def test_guide_is_not_a_vite_application_route(self) -> None:
        main = (ROOT / "web" / "src" / "main.tsx").read_text(encoding="utf-8")
        app = (ROOT / "web" / "src" / "App.tsx").read_text(encoding="utf-8")

        self.assertNotIn("AgentGuide", main)
        self.assertNotIn("/agent-guide", main)
        self.assertNotIn("/agent-guide", app)
        self.assertFalse((ROOT / "web" / "src" / "agent-guide").exists())

    def test_deployed_service_does_not_publish_the_old_guide_route(self) -> None:
        nginx = (ROOT / "deploy" / "nginx.conf").read_text(encoding="utf-8")

        self.assertIn("location = /agent-guide", nginx)
        self.assertIn("location ^~ /agent-guide/", nginx)
        self.assertGreaterEqual(nginx.count("return 404;"), 2)


if __name__ == "__main__":
    unittest.main()
