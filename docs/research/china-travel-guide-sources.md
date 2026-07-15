# 中国目的地旅游指南 PDF 调研

> 调研及下载日期：2026-07-15

## 本轮筛选口径

只选择游客能直接用于规划旅行的资料，内容至少覆盖下列一类：景点、路线、美食、
交通、文化体验、购物或目的地实用信息。

明确排除：旅游产业规划、政策法规、行业标准、导游资格考试资料，以及来源不明的
网盘扫描书。商业平台的高热度攻略只有在再利用许可明确时才会保存；点赞量不能代替
版权授权，也不能代替对内容时效性的检查。

## 已保存的官方指南

| 指南 | 发布方 | 为什么适合 RAG | 抽取情况 |
|---|---|---|---|
| [杭州旅游指南](https://zjjcmspublic.oss-cn-hangzhou-zwynet-d01-a.internet.cloud.zj.gov.cn/jcms_files/jcms1/web3039/site/attach/538/2307051510367229.pdf) | 杭州市文化广电旅游局 | 有城市漫步、遗产、茶文化、美食等实际玩法 | 31 页，有文本层；内容信息截至 2023-04 |
| [深圳外籍人士服务手册 2025](https://www.eyeshenzhen.com/download/%E8%8B%B1%E8%AF%AD%E5%A4%96%E7%B1%8D%E4%BA%BA%E5%A3%AB%E5%9C%A8%E6%B7%B1%E6%9C%8D%E5%8A%A1%E6%89%8B%E5%86%8C2025%E6%9B%B4%E6%96%B0.pdf) | EyeShenzhen / 深圳市政府新闻办公室 | “Exploring Shenzhen”章节覆盖景点、地标、美食、活动、购物和观光巴士 | 29 页，英文文本层完整 |
| [澳门旅游指南 2026](https://content.macaotourism.gov.mo/uploads/mgto_brochures/84b5344e80523fe9698ae6e803d026e8ef84bbcd.pdf) | 澳门特别行政区政府旅游局 | 内容完整且新，覆盖遗产、美食、户外、博物馆、节庆、景点和地图 | 50 页，有繁体中文文本层 |
| [澳门世界遗产 2026](https://content.macaotourism.gov.mo/uploads/mgto_brochures/133d452a1ef0e5cde7068fa6b2f280b9651a150c.pdf) | 澳门特别行政区政府旅游局 | 可补充历史城区、建筑和文化路线知识 | 13 页，图像型 PDF，需 OCR |

完整下载地址、文件哈希和本地路径记录在 `data/knowledge/sources.json`。

## 找到但没有强行缓存的官方指南

- [乐游上海](https://www.meet-in-shanghai.net/)和 [GoChengdu](https://www.gochengdu.cn/en/)
  都是合适的官方游客指南，但主要以持续更新的网站形式提供，本轮没有找到适合直接
  保存的完整新版 PDF。
- [香港旅游发展局电子指南](https://www.discoverhongkong.com/hk-tc/plan/e-guidebooks.html)
  提供真正的游客指南，但其下载服务器拒绝自动下载，因此没有绕过限制或保存不完整文件。

## 后续进入 RAG 前的处理

1. 对前三份 PDF 提取文本并保留页码；对《澳门世界遗产》执行 OCR 和人工抽查。
2. 按“目的地—主题—景点/路线”切块，而不是按固定字符数把不同地点混在一起。
3. 每个片段保留发布方、发布日期、原始链接、页码和语言。
4. 把静态指南限定为玩法和背景知识；开放时间、票价、预约和交通继续实时核验。
