# 人工智能大模型应用 — AI4S 课程展示

2026 秋季课程展示网站（社科博士生 AI4S 工具栈课程的公开展示入口）。

线上地址：<https://haichaozheng.github.io/ai4s-showcase>

## 技术栈

纯静态 HTML + CSS，无构建步骤。直接推送到 GitHub Pages 即可上线。

## 双语结构

网站提供中、英两个版本，导航栏右侧有「中 / EN」切换按钮（样式见 style.css 的 `.nav-lang`）：

| 中文版 | 英文版 |
|---|---|
| 根目录 8 个页面 | `en/` 目录下同名 8 个页面 |
| `notes/week0X.html` 讲义 | `en/notes/week0X.html` 英文讲义 |
| `materials/weekXX/*.md` 实验文档 | 同目录 `*.en.md`（如 `setup.en.md`） |

- 英文页面共享根目录的 `style.css` 与 `favicon.svg`（引用路径为 `../style.css`；`en/notes/` 下为 `../../style.css`）。
- `en/` 主页面中指向材料的链接需加 `../` 前缀（如 `../materials/week01/setup.md`）；`en/weekly.html` 的授课要点链接指向同目录的 `notes/week0X.html`（英文讲义），实验文档主链接指向 `*.en.md`。
- W1–W6 讲义与实验文档已有英文版；W7–W9 发布时需同步创建 `en/notes/` 对应文件与 `*.en.md`。
- `materials/` 下的 `plan.md` 是内部教学预案，不面向学生、不翻译；压缩包（案例数据、智能体参考实现）内的中文内容暂不翻译。
- 英文页面不含中文页底部的维护模板注释；新增材料时以中文页为模板参照，两个文件都要同步更新。

## 页面清单

| 页面 | 说明 |
|---|---|
| index.html | 首页：hero + 六大入口卡片 |
| intro.html | 课程简介：目标、PBL、五模块工具栈、共同 AI 基础工具栈、跨学科适配、评分结构 |
| timeline.html | 项目之旅：9 周 4 阶段里程碑（含交付物徽章） |
| weekly.html | 每周材料：9 周实验文档、数据与学习资料（随课程滚动更新） |
| projects.html | 精彩项目：开源 AI4S 项目精选（按课程五模块归类，非学生项目） |
| resources.html | 课程资源：视频资料、电子书与社区资源 |
| papers.html | 学术前沿：AI × 社会科学重要论文速递与解读 |
| news.html | 产业新闻：AI4S 领域动态 |

注：本站不设"课程公约"页面。

## 维护约定

### 导航与页脚

导航栏与页脚在所有页面中**重复**。修改导航或页脚时，需同步更新全部 HTML 文件的 `<nav>...</nav>` 与 `<footer>...</footer>` 区块——**包括 `en/` 下的 8 个英文页面**（英文页的页脚文案与语言切换链接指向 `../页面名.html`）。

### 新增开源项目卡片（projects.html）

复制下方模板，填入内容后放在 projects.html 对应模块 section 的项目区：

```html
<div class="project-card">
    <div class="project-card-head">
        <div class="project-card-title">项目名称</div>
        <span class="badge badge-live">开源</span>
    </div>
    <div class="project-card-author">机构 · 团队</div>
    <div class="project-card-desc">一两句话说明项目解决什么问题、用什么技术、对本课程哪个模块有参照价值。</div>
    <div class="project-tags">
        <span class="tag">标签</span>
        <span class="tag tag-ai">AI 能力</span>
    </div>
    <div class="project-links">
        <a href="#">GitHub</a>
        <a href="#">论文</a>
    </div>
</div>
```

#### 状态徽章

- `badge-live` 开源（绿）
- `badge-demo` 内测/演示（靛蓝）
- `badge-progress` 快速迭代中（黄）

### 新增每周学习资料（weekly.html + materials/）

1. 将文件放入对应周目录（`materials/week01/` … `materials/week09/`），建议命名：
   - 实验文档：`lab.pdf`（浏览器可直接预览）
   - 数据：`data.zip`（**单文件须小于 100MB**，GitHub 硬限制）
2. 在 weekly.html 对应 `week-card` 的 `material-list` 中，复制页面底部注释里的条目模板，填入文件名、大小与链接；**同步更新 `en/weekly.html` 对应条目**（实验文档主链接与「Download」按钮指向 `*.en.md`，仅中文的文档指向原 `.md`；zip 等仍指原文件且加 `../` 前缀，文案用英文；两页均不挂跨语言按钮）
3. 删除该周的"待发布"占位条目，并把卡片头部徽章 `badge-progress 待发布` 改为 `badge-live 已发布`
4. 阅读资料多为外部链接（论文 DOI / GitHub / 网页），直接用"阅读资料（外部链接）条目模板"
5. **实验文档（.md）为双语维护**：中文版放周目录（如 `setup.md`），英文版放同目录 `setup.en.md`；修改中文 lab 文档时必须同步更新对应 `.en.md`。下载按钮按语言单挂：中文页只挂「下载」按钮指向中文版，英文页只挂「Download」按钮指向 `*.en.md`，不再挂「EN / 中文」跨语言按钮

weekly.html 内已内置注释模板，含本地文件与外部链接两种条目写法。

### 新增新闻条目（news.html）

news.html 内已内置注释模板，复制后填入内容、置于 `.news-list` 顶部即可。

## 本地预览

```bash
python -m http.server 8000
```

浏览器访问 <http://localhost:8000/index.html>
