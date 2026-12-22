# Week 07 · dsh 插件安装实验：profiles 概念、第三方插件装进 web、发现与自查（dsh-plugin-install-lab）

> 本文档是 Week 07 插件实验的**安装篇**：第1节讲概念（profile 是什么、插件树怎么合成），第2节前提检查与安装插件本质，第3节把第三方插件装进课程在用的 `web` profile 并在浏览器里看清"装了=挂上了"的全部证据，第4节给出插件发现与自查工作流，并以安装试用 dsh-ai4scholar 收束为课堂练习，第5节收束机制与安全红线。**全部实验都在 `web`（GUI）profile 上进行**——插件效果直接出现在浏览器里，终端证据点作为"开箱检查"。建议课内讲完第1节、演示第3节、当堂做第4节的安装练习，其余节次作为课后扩展实验。
>
> 本文档所有命令与报错样貌均为 2026-12-17 在课程环境（dsh 0.3.0rc2 / Windows）实测结果。

## 实验目标

**概念**：

- 能用自己的话解释 dsh 的"一切皆插件"架构：profile 是插件树的命名配置
- 能说出插件安装的本质：`dsh plugin add` = pnpm 装包 + 清单登记，全程只动三处磁盘位置
- 能解释"为什么 web 是另外一套 profile"
- 理解插件安装的安全边界：供应链风险、构建授权、版本门控

**动手**：

- 安装/卸载一个第三方插件（dsh-cite），能指出"装了 = 挂上了"的三个证据点，并在浏览器里找到它的效果
- 掌握插件发现渠道与安装前的存在性核实流程，并独立走完一个真实包（dsh-ai4scholar）的核实 → 安装 → 验收 → 试用全流程（第4节练习）

---

## 第1节 · 概念基础：插件机制

### profile 机制：插件树的命名配置

**一句话定义**：profile = 一棵插件树的命名配置。dsh 运行时本身不含任何功能，全部能力是插件；profile 就是"启动时挂载哪些插件、各带什么配置"的一张清单。SDK 脚本里的 `profile="sdk-minimal"` 参数、`dsh web` 命令，本质上都是在**选哪张清单**。

**物理结构**（首次启动 dsh 后由 home 初始化自动生成，位于 `$DSH_HOME/profiles/<名字>/`）：

```
C:\dsh-work\dsh-home-w7\profiles\
├── sdk\               ← 默认标准组合
├── sdk-minimal\       ← 课程用的极简 profile（SDK 脚本路线用的就是它）
│   ├── package.json           ← 声明用哪些插件包（插件树的原料）
│   ├── cordis.yml             ← 根条目列表（空，注释明说"别改我"）
│   ├── cordis.patch.yml       ← 用户补丁层：覆盖/禁用/插入插件条目
│   └── pnpm-workspace.yaml    ← 插件依赖解析
└── web\               ← dsh web 用的 profile（GUI 全家桶；本实验的安装目标）
```

**合成顺序**（后面的层覆盖前面的；0.3.0rc2 实测四层）：

```
bundle 层（按 package.json 的 dsh.profile.bundles 名单顺序，叠起各组合包自带的
            cordis.patch.yml——包作者写好的指令文件，声明"往插件树插入哪些条目、
            各带什么默认配置"；叠出来即插件树的"出厂默认"）
   ↓ 被覆盖
profile 用户层（profiles/<名字>/cordis.patch.yml）
   ↓ 被覆盖
home 级层（$DSH_HOME/cordis.patch.yml——各 profile 共享的机器偏好；可选层：课程
            home 当前无此文件、该层为空；若创建它而写坏，会直接报 "failed to parse patches"）
   ↓ 被覆盖
CLI 层（dsh --patch <文件>，命令行临时叠加，可重复、按参数顺序）
   ↓
最终插件树（启动那一刻合成进内存）
```

**什么是组合包**：自带"挂载说明书"（即上图所说的 `cordis.patch.yml`）的 npm 包。与普通 npm package 的区别：普通包装了只是把代码放进 `node_modules`，并不进插件树；组合包才会被 dsh 在启动时读说明书、把插件挂上树——这就是"装了 ≠ 挂上"的分水岭（识别机制见第3节四步拆解）。

**补丁文件怎么读**：`cordis.patch.yml` 顶层是一个列表，每条就是给插件树的一条"修改指令"——指令只有三种：

| 指令 | 干什么 | 直觉 |
|---|---|---|
| **按 id 改** | 找到 `id` 对应的现有插件，替换它的 `config` | 改 profile 里的一行 |
| **禁用** | 给指定 `id` 写 `disabled: true`，该插件不挂载 | 这道菜先不做了 |
| **insert** | 往树里插入一个全新条目（自制插件贡献的 `cordis.patch.yml` 用的正是它：`- insert:` 下挂 `- id: segregation`、`name: dsh-segregation` 两行） | profile 里添一行新的 |

拿课程 home 的 web profile 补丁第一条（把会话日志钉为不压缩——不打这个补丁会撞什么冲突，见文末"卡住了"）当例子：

```yaml
- id: session-persistence-jsonl          # 改谁：这个 id 对应的插件
  config:                                # 新配置——整体替换而非深合并
    root: !!js dshHomePath('sessions')   # 生成 sessions 目录的实际路径
    compression: none                    # 不压缩，日志可直接打开审计
```

**补丁不跨 profile**：按 id 改只改**这棵树里的这个条目**；同一插件在别的 profile 里要改，得在那边的补丁文件再写一遍（或写 home 级共享补丁，见上方合成顺序）。比如 `session-persistence-jsonl` 在 web/sdk/sdk-minimal 三棵树里都有，课程的 `compression: none` 就写进了 web 和 sdk 各自的补丁文件（sdk-minimal 的默认值已是 none，无需钉）。同一插件在不同 profile 的树里连 id 都可能不同（实测：web 树叫 `session-persistence-jsonl`，sdk-minimal 树叫 `sessions`）

`!!js` 前缀可以加在任何配置值上，意思是"把这个值当 JavaScript 代码在启动时求值"，而不是当普通字符串——例子里的 `dshHomePath('sessions')` 就是一次函数调用，运行时才生成真实路径。

**本课程三个 profile 的实测对照**：

| | `sdk`（默认） | `sdk-minimal`（课程 SDK 路线） | `web`（GUI 路线） |
|---|---|---|---|
| 工具集 | 完整（含文件编辑等） | 持久 shell + 图片读取，无编辑工具 | 浏览器 UI 全家桶 |
| 沙箱 | workspace-write（本机实测 ACL Win32 5 不可用） | **danger-full-access（无沙箱）** | —（GUI 走审批通道） |
| 会话日志压缩 | 默认 zstd（已 patch 为 none） | 默认 none | 默认 zstd（已 patch 为 none） |

极简 profile 要用编辑器需显式打 patch（官方文档"显式启用 str_replace_editor"一节）。课程先跑通 GUI（web）与 sdk-minimal 两条路线，之后可试标准组合（若遇沙箱 ACL 报错则继续用 sdk-minimal）。

### 为什么 web 是另外一套 profile：profile 与 home 的分界

看到上面三个 profile 各自独立，自然的疑问是：GUI 和 SDK 干的是同一个任务，为什么不能共用一套 profile？答案在于 **profile 的切分单位是"应用形态"，不是"用户"或"数据"**：

- **sdk 系**的入口插件是 `sdk-jsonrpc-server`——运行时作为库嵌进你的 Python 进程，靠 JSON-RPC 通信；没有界面、**没有审批通道**（下文"安全边界"里"审批通道不对称"的树级原因就在这）
- **web** 的入口插件是 `webserver` + `web-app`——起 HTTP 服务、托管前端、挂上全套 UI 插件（文件侧栏、终端侧栏、审批弹窗、插件管理器……；`--dump-config` 实测 web 树 **357 个条目** vs sdk-minimal **39 个**）

这两套入口不可互换：GUI 不是"SDK 加了个皮肤"，而是完全不同的顶层应用插件群，一张图纸只能有一种建筑风格——所以必须分成两个 profile。

但数据层确实共享，这是直觉里"应该是一套"的部分：三个 profile **共用同一个 home**——同一份 `sessions/` 日志、同一份 `storages/` 工作区清单，GUI 会话和 SDK 会话在磁盘上是邻居。分界线因此是：

```
数据（sessions、storages、凭据） → home 级共享，三个 profile 共用
能力（插件树）                   → profile 级各自一套，互不相同
```

文末"卡住了"的压缩冲突条目正是这条分界的反面教材：`compression` 是**树里节点**的配置（三个 profile 各配各的），但它们写**同一个数据目录**——树不同、数据共享，一致性校验自然炸。类比：profile 是车型图纸（轿车 / 赛道极简版 / 带客厅的房车），home 是车库——房车和轿车不能共用一张图纸（客厅装不进轿车），但保养记录写在同一个本子里。

**一句话记法**：profile 切的是"能力形态"（装什么插件、怎么对外服务），home 存的是"共享数据"（日志、状态）。

### 自己动手检查 profile

本节要跑的命令：`dsh --profile web --dump-config`——功能一句话：把 web profile 的插件树合成出来，以 YAML 形式完整打印到终端（只读诊断）。

主路径是**在 GUI 里直接问 agent**（它有能力自己跑这些检查命令，命令与输出还会记进本次会话的轨迹日志、随时可回看核对——"用 agent 审计 agent"从第一课就开始）：

> 在 GUI 会话里发："运行 `dsh --profile web --dump-config`，告诉我 `session-persistence-jsonl` 的 `compression` 配置是什么。"

2026-12 课堂实测：agent 会在 GUI 里通过 shell 工具执行该命令并汇报结果（服务进程继承了启动终端的 `DSH_HOME`，子进程可直接用）；追问"插件树长什么样子"它还能按功能分组解读。

**安全边界（必须遵守）**：

- "一切皆插件"意味着**社区插件与第一方插件权限相同**——存在供应链风险。课堂只装教师指定/自制的插件（动手实验见下文各节，选包标准与安全红线在第5节）
- SDK 的极简 profile 固定使用完全访问权限（shell 可修改运行时可见的任何路径）——所以"一次性工作区"纪律（dsh 的任务目录只用新建的空目录，不用个人目录或课程仓库）不是建议，是必需
- 在容器/一次性目录中运行，勿指向个人主目录
- **两条路线的审批通道不对称**：GUI 能当场问"我可以吗"；SDK 非交互会话没有审批通道——所以 SDK 路线的权限边界只能由 profile 事前写死（`sdk-minimal` = 完全访问），一次性工作区纪律是唯一的兜底

**完成标志（概念）**：能解释为什么社区插件要谨慎安装；能一句话解释 profile 是什么、它在磁盘哪里（`$DSH_HOME/profiles/<名字>/`）；能解释"为什么 web 是另外一套 profile"（profile 切能力形态、home 存共享数据）；通过 GUI 问 agent（或自己在终端跑）执行过 `--dump-config` 并找到 `session-persistence-jsonl` 的 `compression` 值。

---

## 第2节 · 前提检查与安装插件本质介绍

### 插件安装的本质：一句话与三处磁盘改动

dsh 插件本质上是 **npm 包**（JavaScript 生态的标准包格式）。它们通常发布在 **npm 仓库（npm registry）**上——JavaScript 世界的"官方包仓库"，地址 `registry.npmjs.org`，角色等同于 Python 世界的 **PyPI**（pypi.org）：pip 从 PyPI 装包，pnpm 从 npm 仓库装包。`dsh plugin add` 的本质就是**让 pnpm 把包装进当前 profile 的目录、并在 profile 的清单里登记**。从头到尾只动三处地方（以本实验的 `web` profile 为例）：

| # | 动了什么 | 位置 | 作用（用 Python 世界类比） |
|---|---|---|---|
| ① | 包本体落盘 | `profiles\web\node_modules\dsh-cite\` | 插件代码本身——类似 pip 装出来的 site-packages |
| ② | 记一笔依赖 | `profiles\web\package.json` 的 `dependencies` | 记下"这个 profile 依赖 dsh-cite"——类似往 requirements.txt 写一行（① 是装好的文件，这行是"该装什么"的清单） |
| ③ | 挂进装载清单 | `profiles\web\package.json` 的 `dsh.profile.bundles` | 记下"启动时把这包**自带的**补丁层叠进插件树"——补丁文件随包携带（manifest 里声明的 `cordis.patch.yml`，机制详见第3节），安装不改写任何补丁文档；**"装了 ≠ 挂上了"的分水岭** |

第3节会把整个过程拆成四步、逐一验证每一步留下的痕迹；这里只需记住一句话：**安装 = pnpm 装包 + 清单登记**，上表三处改动就是第3节的三个证据点。

每个包在 npm 仓库里都有唯一的名字——第4节"装前存在性核实"查的就是这里：直接访问 `registry.npmjs.org/<包名>`，能返回一页 JSON 元数据就说明这个包存在，404 就是不存在。**仓库里没有，就是不存在**——第4节那个编造包的活案例就是这样露馅的。

### 前提检查（三条，缺一先补齐）

对照上面的本质，每条前提"为什么需要"就一目了然：

1. **dsh 已安装**——它提供 `dsh plugin` 命令入口。这条命令是个**转发器**：自己不懂装包，只把参数转发给 pnpm（dsh 运行时本身不含包管理器）。课程路线：在课程 `.venv` 里 `pip install deepseek-harness-sdk`，`dsh` 命令可用；版本记入交付物（`pip show deepseek-harness-sdk`）
2. **`$env:DSH_HOME` 已设为课程 home**——上表三处改动全都发生在 `$DSH_HOME\profiles\<名字>\` 里面，没有这个变量，安装连落点都没有。设为 `C:\dsh-work\dsh-home-w7`（会话级环境变量：每开一个新终端窗口设一次；没设就敲 `dsh` 会报 `the Python runtime command requires an explicit DSH_HOME`——那个包装器故意不回退到 `~/.dsh`）
3. **Node.js 与 pnpm 可用**——**pnpm 是 Node.js 世界的包管理器，扮演 Python 世界里 pip 的角色**：从 npm 仓库下载包、解析依赖、写进 `node_modules`——上表的改动①全是它的活，`dsh plugin` 只负责转发参数。而 dsh 运行时**不自带 pnpm**（实测：无 pnpm 的机器上报 `'pnpm' 不是内部或外部命令`，并在 `profiles/<名>/.plugin-manager/logs/` 留诊断日志），所以要单独装 Node.js——这是本课程"环境零新增"纪律的**唯一例外**。安装：`winget install OpenJS.NodeJS.LTS` 或官网 msi。装不了 Node.js 的同学看教师演示，不影响其余节次

```powershell
node --version    # 有输出即可
pnpm --version    # 有输出即可
```

**完成标志**：能一句话说出插件安装的本质（pnpm 装包 + 清单登记）与三处磁盘改动；三条前提逐项确认（dsh 命令可用、`$env:DSH_HOME` 已设、`node --version` 与 `pnpm --version` 都有输出）。

---

## 第3节 · 安装一个第三方插件：dsh-cite

**为什么装进 `web` profile**：本实验直接把插件装进课程在用的 `web`——GUI 全家桶，装完重启 `dsh web` 就能在浏览器里看到效果，终端证据点作为"开箱检查"。`web` 的压缩补丁课程 home 早已打好（第1节的 profile 补丁层），不会撞 compression 冲突；**自建** profile 才会撞（原因与修法见"卡住了"对应条目）。

**第一步：安装**。

```powershell
dsh plugin --profile web add dsh-cite
```

`web` profile 已存在（首次 `dsh web` 时自动生成的 GUI profile），不需要新建。若你的机器已装过该包，命令会显示 `Already up to date`——下面的证据点依然在，不算失败（教师机器实测如此）。

**这条命令暗地里干了什么？**第2节给了一句话本质与三处磁盘改动，这里把过程拆成四步（对应字段均为 2026-12-17 读盘实测；下面的三个证据点就是这四步留下的痕迹）

1. **装包**：pnpm 把包装进 `profiles\web\node_modules\dsh-cite\`，同时在 profile 自己的 `package.json` 的 `dependencies` 里记一笔。包目录里那份 `package.json` 就是这个包的 **manifest**——包的"身份声明书"：我是谁（name/version）、我依赖什么（dependencies）、我兼容什么版本（engines）、**我向 dsh 声明什么**（`dsh` 字段）
2. **读 manifest**：CLI 读其中 `dsh` 字段
3. **看声明**：发现 `"bundle": { "patch": "./cordis.patch.yml" }`——**组合包**的通行证："我自带一层插件树补丁，请把我挂进树里"
4. **写 bundles**：把 `dsh-cite` 追加进 profile 自己 `package.json` 的 `dsh.profile.bundles` 清单。此后每次 dsh 启动，就按 bundles 顺序把这层的补丁叠进插件树（第1节的合成顺序）

两个容易搞混的 `package.json`：

| 文件 | 是谁的 manifest | 声明什么 |
|---|---|---|
| `profiles\web\package.json` | **profile 自己** | 手上有哪些插件（dependencies）、按什么顺序挂上（bundles） |
| `profiles\web\node_modules\dsh-cite\package.json` | **每个装进来的包**（原料说明书） | `dsh.bundle` / `dsh.client` / `engines` / 它自己的依赖 |

**分叉点在第 3 步**：manifest 没有 `dsh.bundle` 声明的包只走第 1 步——作为普通依赖躺在 node_modules，CLI 打一条一次性警告，bundles 不写、插件树里不会有它的层。这就是"装了 ≠ 挂上了"的机制根源。

**第二步：验证"装了 = 挂上了"**（三个证据点，全部实测）：

1. **bundles 被自动追加**：打开 `C:\dsh-work\dsh-home-w7\profiles\web\package.json`——`dependencies` 里出现 `dsh-cite`（四步的第 1 步），且 `dsh.profile.bundles` 列表被 CLI 自动追加（第 4 步；基于 web 模板的实测结果：`["@deepseek-ai/dsh-base", "@deepseek-ai/dsh-web-app", "dsh-cite"]`）。"装了≠挂上"的分界就在有没有这个追加（机制见上方四步的分叉点）
2. **插件树里出现新层**（主路径：在 GUI 里问 agent——与第1节同款的"用 agent 审计 agent"）：

在 GUI 会话里发：

> 运行 `C:\haichao\teaching\2026-fall\.venv\Scripts\dsh.exe --profile web --dump-config`，把输出里所有以 `# == ` 开头的层标题列给我。

预期：层标题列表里出现 `# == dsh-cite`（其余是官方层 base、web-app 等）。

**这条命令是什么意思？**（三部件拆解）：

| 部件 | 含义 | 注意 |
|---|---|---|
| `.\.venv\Scripts\dsh.exe` | 装 dsh 时落进 `.venv\Scripts\` 的 dsh 包装可执行文件 | `.\` 是相对路径：自己跑要在仓库根 `C:\haichao\teaching\2026-fall`；让 agent 跑就给绝对路径 |
| `--profile web` | 用 web profile（`$DSH_HOME\profiles\web\` 那张清单）合成插件树 | 就是你这几节一直在装包的同一张清单；前提是 `$env:DSH_HOME` 已设（第2节） |
| `--dump-config` | 合成插件树 → 把整棵树的 YAML 打印到终端 → 退出 | **只读诊断**：不起服务、不改任何文件、不影响运行中的实例，可反复跑、无需重启 |

3. **重启后在浏览器里看到它**：重启 `dsh web`（插件树启动时合成，无热重载——装了插件必须重启），浏览器打开带 token 的地址。dsh-cite 的 manifest 声明了 `dsh.client.platform: web`，引文工作台的 UI 组件会注入设置页/侧栏（教师机器实测：web 插件树含 dsh-cite 层，引文库数据实际落盘 `home\data\dsh-cite\library.json`）。GUI 会话里还可以让 agent 调用它的 `cite_*` 工具（如 `cite_health` 检查 Crossref 连通性——需外网可达）。

**注意（实测遇到的真实噪音）**：第三方包可能带 peer 依赖警告——有的包安装时 pnpm 会打印 `[WARN] Issues with peer dependencies found`。警告不等于失败：以上三个证据点都在，安装即成功。本次安装 dsh-cite 实测干净、无任何警告（它未声明 peerDependencies）。拿不准时看诊断日志 `profiles\web\.plugin-manager\logs\` 下的 pnpm.log。

**第三步：卸载**。

```powershell
dsh plugin --profile web remove dsh-cite    # 依赖与对应的层一起移除（实测验证：卸载后 package.json 的 dependencies 清空、bundles 缩回原样，--dump-config 里 dsh-cite 层消失）
```

**完成标志**：能复述 `dsh plugin add` 的四步暗箱，并指出"装了 ≠ 挂上了"的分叉发生在第几步；能指着 `package.json` 和 `--dump-config` 输出说出"装了"与"挂上了"分别对应什么；能在浏览器里找到 dsh-cite 的效果。

> **想亲手写一个插件？** 第4节的生态空白调研（社会仿真方向没有现成插件）正指向这个方向。

---

## 第4节 · 插件发现与自查工作流

课堂装的包是教师指定的；课后想自己找插件，发现渠道与"装前核实"同样重要。

**发现渠道**（两个，性质不同）：

| 渠道 | 数据来源 | 规模（2026-12-17） | 附加价值 |
|---|---|---|---|
| awesome-dsh-plugin.com | npm 目录 | 15,841 条 | 每条带**能力扫描**标记（fs-write/network 等）与红线提示 |
| dshfind.com | GitHub topic `dsh-plugin` 抓取的公开仓库 | 39,872 条、24,274 位作者 | S/A/B/C 评级、star/下载量排序；另有 **Cordis 论文精读**栏目（想深入插件机制的推荐读物） |

教师机器的 `web` profile 里挂着官方的 `@deepseek-ai/dsh-experimental-plugin-market-bundle`（实验性插件市场 bundle），但**别在 GUI 里靠它逛市场或加索引源**：抓回索引后要派一个 worker 线程去解析，而 sealed SDK 运行时加载不了那个 worker（报 `Cannot find module ...worker.cjs`，详见文末"卡住了"）。插件发现请用上面表格里那两个目录站（浏览器直接开），安装用 `dsh plugin add`。

**三个局限——为什么"在列 ≠ 可信"**：

1. **上榜门槛低**：dshfind 只要求给自己的仓库打 `dsh-plugin` topic——收录是抓取结果，不是审核结论
2. **GitHub 仓库 ≠ npm 包**：站上有些包没发布 npm，页面给的 `dsh plugin add <名>` 会 404；走 git 安装又撞上第5节红线 2（`allowBuilds` 授权 + 锁 commit）
3. **评级 ≠ 安全审计**：S/A/B/C 是社区信号；真正的能力红线要看目录站的能力扫描（如某包被标 `uses plaintext http:// ...`）并自己读源码确认

**装前核实工作流**（红线 5 的落地，三步）：

1. **存在性**：`registry.npmjs.org/<包名>` 与声称的 GitHub 仓库，**两个渠道都要查**
2. **健康度**：月下载量、版本迭代历史、star/fork、目录站的能力扫描标记
3. **读源码**：README + `package.json` manifest（是否声明 `dsh.bundle`、`engines` 范围、依赖列表）

**活案例（2026-12-17 实测）**：`dsh-social-simulation`——多个 SEO"插件目录"站把它列为"百万 agent 社交模拟"插件，但 npm 仓库 404、声称的 GitHub 仓库 404（作者账号存在、33 个公开仓库逐一扫描无此仓库）、15,841 条目的 awesome-dsh-plugin 目录亦无此条——**典型编造包**：目录站编造条目、AI 回答转手引用。若照单安装只会撞 404。

### 课堂练习：安装试用 dsh-ai4scholar

上面是编造包的反例；这个练习走一遍**正面的完整闭环**：按核实工作流验一个真包，装上、验收、试用。包为教师指定（满足第1节安全边界），主题正是学术研究——多源文献检索、引用图、全文读、本地 Zotero 库、专利与科研绘图，与本课程定位高度契合。它由本节发现渠道 awesome-dsh-plugin.com 收录，包页直达：<https://awesome-dsh-plugin.com/p/literaf/dsh-ai4scholar/> （浏览器直接打开，可看功能介绍、安装命令与能力扫描标记；核实存在性仍以 npm 仓库为准）。

**第0步 装前核实**（把上面三步亲手走一遍；下列数值均为 2026-12-22 实测）：

| 步骤 | 结果 |
|---|---|
| **存在性** | `registry.npmjs.org/dsh-ai4scholar` 返回 JSON：最新 **0.8.10**、32 个版本、建档 2026-08-16、最后更新 2026-12-21——活跃维护，非编造 |
| **健康度** | 目录站显示 ★55、30 天下载 16,642；能力扫描标出较大的能力面（shell 命令/读文件/网络访问/凭据/环境变量/运行时内部）——第三方代码以你本人权限运行，装前要读源码 |
| **读源码** | manifest 声明 `dsh.bundle`（组合包通行证）与 `client.platform: web`（注入侧栏 UI）；`engines.node: >=22.19.0`；直接依赖仅 2 个；AGPL-3.0-only、单一维护者、GitHub 仓库公开带 CI |

**第1步 安装**：

```powershell
dsh plugin --profile web add dsh-ai4scholar    # npm 预构建产物、无需构建授权（对照第5节红线 2 的 git 安装）
```

若显示 `Already up to date`，说明课程 home 已带该包（教师已预装）——证据点依然在，不算失败（同第3节处置）。

**第2步 三证据点验收**（方法与第3节相同；三点均为教师机 2026-12-22 实测）：

1. **两本账都记了**：打开 `profiles\web\package.json`——`dependencies` 出现 `dsh-ai4scholar: ^0.8.10`，`dsh.profile.bundles` 名单末尾追加 `"dsh-ai4scholar"`（第 8 项）
2. **插件树新层**：`--dump-config` 的层标题里出现 `# == dsh-ai4scholar`，条目 `id: ai4scholar`、无 disabled 标记（GUI 提示词同第3节证据点 2）
3. **重启后 GUI 可见**：重启 `dsh web`（插件树启动时合成，旧实例不会自动带上新包），侧栏出现 **Ai4Scholar** 工作区入口

**第3步 试用——课堂只用免费通道**：

- **侧栏直接搜**（不调聊天模型）：打开 Ai4Scholar 工作区，选 **arXiv** 源搜一次——arXiv / bioRxiv / medRxiv 免费且无需账号（未登录时按提示选 "Switch to free arXiv"）
- **会话里搜**：GUI 会话发 `/ai4s-search` 加主题（如 `/ai4s-search 搜 arXiv 关于信息传播的论文`）——聊天模型走课程的 DeepSeek key
- **本地 Zotero 面板**：需 Zotero 7+ 桌面端安装并保持运行；没装的同学跳过此项
- **收费通道不要求学生注册付费**：Semantic Scholar / PubMed / Google Scholar / 中文文献 / 专利 / AI 绘图需 ai4scholar.net 账号与 credits——教师演示可选
- **如实告知**：README 披露点按工作区"低余额提醒"按钮会向服务商上报事件类型与通知 ID（明示排除凭据、余额、券码与研究内容）

**两个实测注记**：

- **Node 版本**：该包 `engines.node` 要求 ≥22.19.0，课程机器实测 v22.16.0——pnpm 只警告不拦截，安装与挂载照常。第5节红线 3"engines 声明既别全当强制、也别全当摆设"又多一个实例
- **它自带的 `node_modules\dsh-ai4scholar\cordis.patch.yml` 注释本身就是教材**：说明这层如何被追加进 bundles、如何在 profile 补丁里覆盖（config 整体替换、要保留的键须写全）、API key 走凭据服务（key 本体不落 config）——顺手对照第1节合成顺序与第3节四步暗箱

**卸载**（同第3节）：`dsh plugin --profile web remove dsh-ai4scholar`；课后是否保留在课程 home，由教师决定。

**练习完成标志**：能独立完成 dsh-ai4scholar 的"三步核实 → 安装 → 三证据点 → 免费通道搜一次"；能说出每个证据点对应核实工作流的哪一步。

**生态空白调研**（也是一次"研究机会识别"的示范）：npm 关键词搜索、awesome-dsh-plugin 15,841 条、dshfind 39,872 条——三个池子全部扫过，**没有**谢林/隔离/ABM/信息传播/群体极化类插件。社会仿真方向在 dsh 生态是空白——这正是课程安排你亲手写一个的原因：自制插件就是独占资产。

**"独占资产"怎么变现：三条可能的盈利路径**（以刚练习过的 dsh-ai4scholar 为样本，以下信息均来自其公开 README 与 npm 记录）：

1. **免费插件 + 付费服务层（样本最全的模式）**：插件免费开源、只做获客入口，钱放在自建的后端服务里。ai4scholar 实测：arXiv / bioRxiv / DOI 解析免费且无需账号（获客）；Semantic Scholar / PubMed / Google Scholar / 中文文献 / 专利 / AI 绘图需 ai4scholar.net 账号、按 credits 计费（变现）；同账号打通 PlotFig、Fulltext 两个姊妹插件（交叉销售 + 留存），另有微信社群（中文市场）。一句话记住：**钱不在插件里，在服务里**——插件是门面，真正卖的是背后的 API 聚合、数据整合与持续成本
2. **双重许可（给商用留后门）**：开源许可 + 单独的商业许可。ai4scholar 用 AGPL-3.0（衍生作品必须开源）+ COMMERCIAL-LICENSE.md（企业想闭源使用须购买授权）；若选 MIT，任何人都能拿去闭源商用——自制插件若有商业价值，许可声明是第一个要做的决定
3. **科研/职业资产（对博士生最确定的"收益"）**：生态空白方向的插件不必直接变现——成为你自己的研究工具、可引用的开源成果、求职信号；独占资产的价值最先在这里兑现

**三个诚实前提**（生态现状，2026-12 实测口径）：

- dsh 还在 developer preview（本课程 0.3.0rc2），生态早期、付费用户池小——类比早期平台头几年的机会，但别指望它成主业
- **没有官方付费市场**：实验性插件市场 bundle 尚未成形（课程 home 里连索引都被禁用，见"卡住了"）；ai4scholar 的收费走自建账号体系、不经任何市场——获客全靠自己
- 收益是**持续服务收入**：developer preview 阶段 engines 版本门控与接口变动会逼着你跟着更新（第5节红线 3）——"一次开发、躺着收钱"的前提不成立

**完成标志**：能说出两个发现渠道的数据来源与区别；能对任意一个包名跑一遍存在性核实工作流；能说出插件变现的核心逻辑（插件是入口、服务是收入）与任一前提。

---

## 第5节 · 机制小结与安全红线

**机制小结**（实验做完再读，每句都有上文的实测量产）：

- `dsh plugin --profile <名> <pnpm 子命令>` = 在 profile 目录内转发给 pnpm；profile 不存在时自动以 base 打底创建（本实验用的 `web` 已存在）
- `add` 的四步暗箱：**装包进 node_modules → 读包的 manifest → 看 `dsh.bundle` 声明 → 追加进 profile 的 bundles**（完整分解见第3节）；没有 `dsh.bundle` 声明的包只走第一步——"装了 ≠ 挂上了"的机制根源
- **组合包**（manifest 声明 `dsh.bundle`、自带一个 patch 配置层的包）才会被 CLI 自动追加进 `dsh.profile.bundles`、参与插件树合成；没声明的只是普通依赖（一次性警告、不激活）
- 安装后**必须重启** dsh 才生效（插件树启动时合成一次，无热重载）；本地路径安装走 pnpm link，改代码重启即生效、无需重装
- 验证挂载永远用 `--dump-config` 看层（`# == <包名>`）；主路径是在 GUI 里让 agent 替你跑（第3节证据点 2）——它是只读诊断、独立子进程，无需重启运行中的实例
- 插件贡献的 patch 层叠在 bundle 层之上、profile 用户补丁层之下（完整四层顺序见第1节）

**安全红线**：

1. **第三方插件与第一方插件权限相同**——存在供应链风险。课堂只装教师指定的包；个人课后挑选前先去它的 GitHub 仓库读一遍
2. **从 git 安装 = 允许对方代码在你机器上执行**：git 安装拉源码而非构建产物，需要包的 `prepare` 构建脚本运行，而 pnpm ≥10 默认拒绝——首次 `add` 会失败并提示你在 profile 的 `pnpm-workspace.yaml` 里写 `allowBuilds: <包名>: true` 授权。**这一步授权的是"该包的代码在安装时于你的机器上运行"，且在 agent 的任何沙箱之外**。只对源码可信的包授权，并锁定 commit（`github:作者/仓库#<提交哈希>`），防止后续推送悄悄改变实际运行的内容。npm 已发布的预构建包（如本实验的 dsh-cite，纯预构建产物、无 postinstall/prepare 脚本）没有这道坎——这也是课堂选包优先 npm 渠道的原因
3. **版本门控**：官方教程建议组合包用 `engines.dsh` SemVer 范围声明支持的 dsh 版本，安装与启动时会校验（本实验的包声明 `>=0.2.2-rc.3`，实测通过 0.3.0rc2 的校验）。但 engines 声明并非全部强制——本包还声明 `engines.node: ^22.19.0 || >=24.0.0`，课程机器 Node 为 v22.16.0（低于声明范围），pnpm 并未拦截、运行如常：声明的范围既别全当强制、也别全当摆设，以安装与启动时的实际报错为准。developer preview 迭代快，插件与 dsh 的版本兼容以安装时的报错为准——报错也是信息，记入交付物
4. **交付物记录**：装的包名 + 版本号（`pnpm list --profile` 或 package.json 里都有）、遇到的警告与处置
5. **插件名可能是编造的**：AI 回答与 SEO"插件目录"站会列出不存在的包（活案例见第4节）。安装任何第三方包前，先去两个权威渠道核实存在性：`registry.npmjs.org/<包名>` 与 GitHub 仓库

**实验结束清理**（离开前执行；web profile 目录本身不删）：

```powershell
dsh plugin --profile web remove dsh-cite
```

**完成标志（全实验）**：能独立完成"安装第三方插件 → 三证据点验证 → 浏览器看到效果 → 卸载"全流程；能解释 bundles 自动追加的条件；能说出 git 安装时 `allowBuilds` 授权的确切语义；能对任意包名跑一遍存在性核实工作流。

---

## 卡住了

- **`'pnpm' 不是内部或外部命令`** → Node.js 没装或不在 PATH；装完重开终端。看教师演示也可以
- **`dsh: the Python runtime command requires an explicit DSH_HOME`** → 当前终端没设 `$env:DSH_HOME`；设成课程 home（`C:\dsh-work\dsh-home-w7`）再跑（第2节）。这个包装器故意不用 `~/.dsh` 兜底
- **安装被拒 `Cannot validate installed package ... SyntaxError`** → 多半是 BOM 头；用 VS Code / Cursor 以 UTF-8 无 BOM 保存
- **安装后 `--dump-config` 里没有新层** → 看 CLI 有没有打"不激活任何层"的一次性警告——说明该包没声明 `dsh.bundle`，只是普通依赖；确认你装的是组合包
- **启动报 compression 冲突**（`uses .jsonl, but this backend is configured for compression "zstd"`）→ 你**自建**了 profile：补丁不跨 profile 继承，课程 home 只给 web/sdk 钉了 `compression: none`（sdk-minimal 的默认值已是 none，无需钉）。给新 profile 的 `cordis.patch.yml` 写一遍（config 是整体替换，须连同 root 一起写）：`- id: session-persistence-jsonl` / `config:` / `root: !!js dshHomePath('sessions')` / `compression: none`。用课程 `web` profile 做本实验不会撞到这条
- **GUI 里 agent 跑不了 `dsh.exe` / 说找不到命令** → ① 给绝对路径 `C:\haichao\teaching\2026-fall\.venv\Scripts\dsh.exe`（agent 的工作目录未必在仓库根）；② 确认 `$env:DSH_HOME` 已设（第2节）；③ 还不行就自己在终端跑、把输出贴给 agent 解读
- **端口被占用 `EADDRINUSE`** → 上次启动的孤儿子进程还活着（Windows 上 `dsh.exe` 只是启动壳，杀掉壳可能留下孤儿子进程继续占端口）：`Get-NetTCPConnection -State Listen -LocalPort <端口>` 找到真正占端口的进程再杀
- **GUI 插件市场「添加索引源」报 `Could not fetch <索引地址>: Cannot find module '…\dsh-plugin-market\lib\worker.cjs'`** → sealed SDK 运行时的兼容性断裂：市场抓回索引后要派一个 worker 线程去解析（`new Worker` 指向包内 `lib/worker.cjs`，路径由 `import.meta.url` 推出），而 sealed 运行时里所有模块都落在虚拟快照 `C:\snapshot\…` 下，worker 线程加载不了这个 `.cjs` → 报错，**不是你的操作问题**。**处置**：课程 home 已把 web profile 里 plugin-market 的 `indexes` 置空（避免重启后自动抓索引再触发）；插件发现走本节目录站、安装走 `dsh plugin add`，别在 GUI 市场里加索引源
- 插件**开发**相关的卡点（工具注册报错、agent 找不到自定义工具、改了代码不生效）→ 不在本文范围：本文只覆盖第三方插件的安装、验证与使用
- 卡住 → 问 AI（附报错）→ 同学互助 → 举手教师