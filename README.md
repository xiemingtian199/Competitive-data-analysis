# Competitive Data Analysis Skill

一个面向电商竞品资料的 Codex Skill：把商品文件夹中的主图、详情页、SKU、券后价、评论、问大家与证据材料，整理成可核验的产品竞争力对比和销售增长动作。

## 能解决什么

- 复用既有“产品竞争力表格”结构；
- 区分可确认事实、页面宣称与待核验证据；
- 按实际付费数量统一券后单位价；
- 识别默认评论、历史 SKU、商品 ID 错配等数据质量问题；
- 对比我品与直接竞品，分配价格、架构、证据、体验等对标角色；
- 输出 P0/P1/P2 产品、包装、页面、SKU、价格和口碑动作；
- 在缺少流量、成交、毛利等数据时保留边界，不虚构销售增幅。

## 目录

```text
competitive-data-analysis/
├── SKILL.md
├── agents/openai.yaml
├── references/workbook-contract.md
├── references/evidence-and-decision-rules.md
└── scripts/price_metrics.py
```

## 安装

将 `competitive-data-analysis` 文件夹复制到 Codex 的个人 Skill 目录：

```text
$CODEX_HOME/skills/competitive-data-analysis
```

Windows 默认通常是：

```text
C:\Users\<用户名>\.codex\skills\competitive-data-analysis
```

重新打开 Codex 后即可使用。

## 调用示例

```text
Use $competitive-data-analysis 分析这些电商产品文件夹，恒品是我品；
价格按券后到手价统一，输出产品竞争力对比、证据缺口与30/60/90天增长动作。
```

## 验证

Skill 已通过结构校验、Python 语法校验、价格核算脚本测试，并用多竞品水杨酸棉片资料和单竞品防晒面罩资料做过前向测试。
