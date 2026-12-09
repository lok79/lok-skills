# Fhip（中文对照版）

> **本文件仅为中文对照，供阅读；技能执行以英文原版 [SKILL.md](SKILL.md) 为准。**
> 要改规则请改英文原版——改这里不生效。英文原版更新后本文件不会自动跟上。
> 对照基准：2026-12-09 的英文原版。

**技能元信息（frontmatter 翻译）**

- **name**: `fhip`
- **description**: `/ship` 的通用技术栈模式：同一套澄清后的构建（spec、票、构建、审查、验收、交付），但每一个技术栈事实都由项目档案（`docs/agents/acceptance.md`）提供，而不是靠内建的假设。这是澄清后构建的点火器——只在用户明确要求时调用，绝不自行启动。
- **argument-hint**: 不传参（直接 fhip 当前对话）

---

# Fhip

原样运行 `/ship`，三处替换：

1. **命名空间**：ship 说 `ship` / `ship/` / `../.ship-worktrees/` 的地方，一律读作 `fhip` / `fhip/` / `../.fhip-worktrees/`。
2. **Preflight 多一步**：`docs/agents/acceptance.md` 缺失或缺关键事实 → 调 Skill 工具取 `survey`；它写档案并播报——不中断。
3. **验收**：ship 的**验收**一步委派 `verify`（`/Users/lok/.agents/skills/verify/SKILL.md`）而不是 `accept`——按档案登记的缝逐条驱动，而不是 accept 的「HTTP 重放 + 样式那一遍」。在本会话里直接用 Skill 工具调 `verify`；它是 skill，不是子代理——不要派 acceptor 那种子代理。「有可达断言才跑」这个判断不变。
