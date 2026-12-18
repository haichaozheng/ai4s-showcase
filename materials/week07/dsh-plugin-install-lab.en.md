# Week 07 · dsh Plugin Installation Lab: the profile Concept, Installing a Third-Party Plugin into web, Discovery and Self-Check (dsh-plugin-install-lab)

> This document is the **installation half** of the Week 07 plugin lab: Section 1 covers the concepts (what a profile is, how the plugin tree is composed); Section 2 covers prerequisite checks and the essence of installing a plugin; Section 3 installs a third-party plugin into the `web` profile used by the course and shows, in the browser, all the evidence that "installed = mounted"; Section 4 gives the after-class plugin discovery and self-check workflow; Section 5 wraps up the mechanics and the security red lines. **All hands-on work is done on the `web` (GUI) profile** — plugin effects appear directly in the browser, with the terminal evidence points serving as "unboxing inspection". We recommend covering Section 1 in class and demonstrating Section 3, then treating the remaining sections as after-class extended exercises.
>
> All commands and error outputs in this document were verified on 2026-12-17 in the course environment (dsh 0.3.0rc2 / Windows).

## Lab Objectives

**Concepts**:

- Be able to explain dsh's "everything is a plugin" architecture in your own words: a profile is a named recipe for a plugin tree
- Be able to state the essence of plugin installation: `dsh plugin add` = pnpm package installation + manifest registration, touching only three places on disk in the whole process
- Be able to explain "why web is a separate profile"
- Understand the security boundaries of plugin installation: supply-chain risk, build authorization, version gating

**Hands-on**:

- Install/uninstall a third-party plugin (dsh-cite), be able to point out the three evidence points that "installed = mounted", and find its effect in the browser
- Master the plugin discovery channels and the pre-installation existence-verification workflow

---

## Section 1 · Conceptual Foundations: The Plugin Mechanism

### The profile mechanism: a named recipe for the plugin tree

**One-sentence definition**: a profile = a named recipe for a plugin tree. The dsh runtime itself contains no functionality at all — all capability comes from plugins; a profile is simply the list that says "which plugins are mounted at startup, and with what configuration". The `profile="sdk-minimal"` parameter in SDK scripts and the `dsh web` command both essentially amount to **choosing which list to use**.

**Physical structure** (auto-generated on first startup by the home initialization, located at `$DSH_HOME/profiles/<name>/`):

```
C:\dsh-work\dsh-home-w7\profiles\
├── sdk\               ← 默认标准组合
├── sdk-minimal\       ← 课程用的极简配方（SDK 脚本路线用的就是它）
│   ├── package.json           ← 声明用哪些插件包（配方原料）
│   ├── cordis.yml             ← 根条目列表（空，注释明说"别改我"）
│   ├── cordis.patch.yml       ← 用户补丁层：覆盖/禁用/插入插件条目
│   └── pnpm-workspace.yaml    ← 插件依赖解析
└── web\               ← dsh web 用的配方（GUI 全家桶；本实验的安装目标）
```

**Composition order** (later layers override earlier ones; four layers verified on 0.3.0rc2):

```
bundle 层（package.json 的 dsh.profile.bundles 按序列出的各组合包，默认配置）
   ↓ 被覆盖
profile 用户层（profiles/<名字>/cordis.patch.yml）
   ↓ 被覆盖
home 级层（$DSH_HOME/cordis.patch.yml——各 profile 共享的机器偏好；实测存在，
            文件写坏会直接报 "failed to parse patches"）
   ↓ 被覆盖
CLI 层（dsh --patch <文件>，命令行临时叠加，可重复、按参数顺序）
   ↓
最终插件树（启动那一刻合成进内存）
```

**How to read a patch file**: `cordis.patch.yml` is a list at the top level, and each entry is one "modification instruction" for the plugin tree — there are only three kinds of instruction:

| Instruction | What it does | Intuition |
|---|---|---|
| **Modify by id** | Finds the existing plugin with the given `id` and replaces its `config` | Changing one line in the recipe |
| **Disable** | Writes `disabled: true` for the given `id`; that plugin is not mounted | Skip this dish for now |
| **insert** | Inserts a brand-new entry into the tree (this is exactly what the `cordis.patch.yml` contributed by a self-made plugin uses: under `- insert:` come the two lines `- id: segregation` and `name: dsh-segregation`) | Adding a new line to the recipe |

Take the first entry of the course home's web profile patch (pinning the session log to uncompressed — see the "Troubleshooting" entry at the end for what conflict you would hit without this patch) as an example:

```yaml
- id: session-persistence-jsonl          # 改谁：这个 id 对应的插件
  config:                                # 新配置——整体替换而非深合并（坑 1）
    root: !!js dshHomePath('sessions')   # 生成 sessions 目录的实际路径
    compression: none                    # 不压缩，日志可直接打开审计
```

Two pitfalls, both actually hit in the course:

1. **config is replaced wholesale, not deep-merged**: the config you write **entirely replaces** the entry's original configuration — if you write only the single line `compression: none`, the original `root` configuration is lost and the plugin simply stops working. So when you change one item you must write out all the remaining configuration together (which is why the example above includes `root` as well; see the "Troubleshooting" entry at the end for what the conflict error looks like and how to fix it)
2. **Check the host when disabling**: some plugins are also the **host** of UI components — for example, the directory dialog UI is carried by `directory-picker`; disable it and the "Select workspace" entry point in the GUI disappears along with it

**Patches do not cross profiles**: modifying by id only changes **that entry in that tree**; if the same plugin needs to be modified in another profile, you must write it again in that profile's patch file (or write a home-level shared patch — see the composition order above). For example, `session-persistence-jsonl` exists in all three trees web/sdk/sdk-minimal, and the course's `compression: none` was written into the patch files of web and sdk separately (sdk-minimal's default value is already none, so no patch is needed there). The same plugin may even have a different id in different profiles' trees (verified: it is called `session-persistence-jsonl` in the web tree and `sessions` in the sdk-minimal tree)

The `!!js` prefix can be added to any configuration value, meaning "evaluate this value as JavaScript code at startup" rather than treating it as an ordinary string — the `dshHomePath('sessions')` in the example is a function call that produces the real path only at runtime.

**Verified comparison of the three profiles in this course**:

| | `sdk` (default) | `sdk-minimal` (course SDK route) | `web` (GUI route) |
|---|---|---|---|
| Tool set | Full (includes file editing, etc.) | Persistent shell + image reading, no editing tools | Full browser UI suite |
| Sandbox | workspace-write (ACL Win32 5 unavailable in local testing) | **danger-full-access (no sandbox)** | — (GUI goes through the approval channel) |
| Session log compression | Default zstd (already patched to none) | Default none | Default zstd (already patched to none) |

For a minimal profile to use an editor you must explicitly patch it in (the "explicitly enable str_replace_editor" section of the official documentation). The course first runs through the GUI (web) and sdk-minimal routes; afterwards you may try the standard combination (if you hit sandbox ACL errors, keep using sdk-minimal).

### Why web is a separate profile: the boundary between profile and home

Seeing the three profiles above as independent, the natural question is: GUI and SDK do the same job, so why can't they share one profile? The answer lies in **the profile's unit of partitioning being the "application form", not the "user" or the "data"**:

- The **sdk family's** entry plugin is `sdk-jsonrpc-server` — the runtime is embedded as a library into your Python process and communicates via JSON-RPC; there is no interface and **no approval channel** (this is the tree-level reason for the "asymmetry of approval channels" under "Security boundaries" below)
- **web's** entry plugins are `webserver` + `web-app` — they start an HTTP server, host the front end, and mount the full suite of UI plugins (file sidebar, terminal sidebar, approval dialogs, plugin manager, …; `--dump-config` verified: the web tree has **357 entries** vs. **39** for sdk-minimal)

These two entry sets are not interchangeable: the GUI is not "the SDK with a skin added" but an entirely different set of top-level application plugins — one blueprint can only have one architectural style, so the two must be split into two profiles.

The data layer, however, is indeed shared — this is the part that intuition says "should be one set": the three profiles **share the same home** — the same `sessions/` logs, the same `storages/` workspace registry; GUI sessions and SDK sessions are neighbors on disk. The boundary is therefore:

```
数据（sessions、storages、凭据） → home 级共享，三个 profile 共用
能力（插件树）                   → profile 级各自一套，互不相同
```

The compression-conflict entry in "Troubleshooting" at the end is precisely the counter-example that illustrates this boundary: `compression` is a configuration of **a node in the tree** (each of the three profiles configures its own), but they write to **the same data directory** — different trees, shared data, so the consistency check naturally blows up. Analogy: a profile is a car model blueprint (sedan / track minimal edition / motorhome with a living room), and the home is the garage — a motorhome and a sedan cannot share one blueprint (the living room won't fit into a sedan), but the maintenance records are written in the same notebook.

**One-sentence mnemonic**: a profile partitions the "capability form" (which plugins are installed, how the system serves the outside world); the home stores the "shared data" (logs, state).

### Inspecting the recipe yourself

The main path is to **ask the agent directly in the GUI** (it is capable of running these check commands itself, and the commands and outputs are also recorded in this session's trajectory log for review at any time — "auditing the agent with the agent" starts from the very first lesson):

> In a GUI session, send: "Run `dsh --profile sdk-minimal --dump-config` and tell me what the `compression` configuration of `session-persistence-jsonl` is."

Verified in the December 2026 class: the agent runs the command through the shell tool in the GUI and reports the result (the service process inherited `DSH_HOME` from the launching terminal, so the child process can use it directly); if you follow up asking "what does the plugin tree look like", it can even interpret it grouped by function — the commands and outputs of this exchange are all recorded in the session trajectory, making it review material in itself. If the agent says it cannot find the command or environment, fall back to running the terminal commands yourself (both verified working, assuming `$env:DSH_HOME` is set):

```powershell
.\.venv\Scripts\dsh.exe --profile sdk-minimal --dump-config            # 看合成后的完整插件树（YAML）
.\.venv\Scripts\dsh.exe --profile sdk-minimal --dump-config-schema     # 看该 profile 全部插件的配置 schema（JSON，含默认值；0.3.0rc2 实测必须带 --profile）
```

The `--profile web --dump-config` run in Section 3 follows the same pattern — the breakdown of the GUI prompt and command into three parts is in Section 3, evidence point 2.

There is also one disaster-recovery command that **should not be run in class** (it overwrites the profile entirely), to be used only when a configuration has been broken and needs to be reset:

```powershell
.\.venv\Scripts\dsh.exe --profile sdk-minimal --from-default-profile sdk-minimal  # 用官方模板重建被改坏的 profile
```

**Why this design is worth remembering**: ① Reproducibility = auditability — your behavior boundaries (permissions, tool set, log format) are all written in YAML in the profiles directory; they are files, diffable, and can be included in deliverables — far more solid than "what you clicked in the interface"; ② This is where "everything is a plugin" lands — even the compression method and sandbox switches are plugin configuration entries; there is no hard-coded privileged kernel; ③ Every pitfall encountered earlier (sandbox, compression conflicts, picker) ultimately converges to "changing one line in one recipe" — when troubleshooting dsh, first ask "which recipe did this process start with".

**Security boundaries (must be observed)**:

- "Everything is a plugin" means **community plugins have the same privileges as first-party plugins** — supply-chain risk exists. In class, install only teacher-specified/self-made plugins (see the individual sections below for the hands-on lab; package-selection criteria and security red lines are in Section 5)
- The SDK's minimal profile uses full access by default (the shell can modify any path visible to the runtime) — so the "disposable workspace" discipline (use only newly created empty directories as dsh's task directory, not personal directories or the course repository) is not a suggestion but a requirement
- Run in a container/disposable directory; do not point it at your personal home directory
- **The approval channels of the two routes are asymmetric**: the GUI can ask "may I?" on the spot; a non-interactive SDK session has no approval channel — so the permission boundary of the SDK route can only be fixed in advance by the profile (`sdk-minimal` = full access), and the disposable-workspace discipline is the only backstop

**Completion marker (concepts)**: able to explain why community plugins require careful installation; able to explain in one sentence what a profile is and where it lives on disk (`$DSH_HOME/profiles/<name>/`); able to explain "why web is a separate profile" (profiles partition the capability form, the home stores shared data); having run `--dump-config` by asking the agent through the GUI (or running it yourself in the terminal) and found the `compression` value of `session-persistence-jsonl`.

---

## Section 2 · Prerequisite Checks and the Essence of Plugin Installation

### The essence of plugin installation: one sentence and three disk changes

dsh plugins are essentially **npm packages** (the standard package format of the JavaScript ecosystem). They are usually published on the **npm registry** — the JavaScript world's "official package repository", at `registry.npmjs.org`, playing the same role as **PyPI** (pypi.org) in the Python world: pip installs packages from PyPI, pnpm installs packages from the npm registry. The essence of `dsh plugin add` is **having pnpm install the package into the current profile's directory and register it in the profile's manifest**. From start to finish it touches only three places (using this lab's `web` profile as an example):

| # | What changes | Location | Purpose (with a Python-world analogy) |
|---|---|---|---|
| ① | The package lands on disk | `profiles\web\node_modules\dsh-cite\` | The plugin code itself — similar to the site-packages that pip produces |
| ② | A dependency is recorded | `dependencies` in `profiles\web\package.json` | Records "this profile depends on dsh-cite" — similar to writing a line into requirements.txt (① is the installed files; this line is the "what should be installed" list) |
| ③ | Added to the load manifest | `dsh.profile.bundles` in `profiles\web\package.json` | Records "at startup, layer in this package's **own** patch layer onto the plugin tree" — the patch file ships with the package (the `cordis.patch.yml` declared in the manifest; see Section 3 for the mechanism), and installation does not rewrite any patch document; **the watershed between "installed ≠ mounted"** |

Section 3 breaks the whole process into four steps and verifies the trace left by each step one by one; here you only need to remember one sentence: **installation = pnpm package installation + manifest registration**, and the three changes in the table above are the three evidence points of Section 3.

Every package has a unique name on the registry — this is what Section 4's "pre-installation existence check" looks at: visit `registry.npmjs.org/<package-name>` directly; if it returns a page of JSON metadata the package exists, and a 404 means it does not. **If it is not in the repository, it does not exist** — that fabricated package in Section 4's live example was exposed exactly this way.

### Prerequisite checks (three items; make up any that are missing)

Against the essence above, why each prerequisite is needed becomes obvious at a glance:

1. **dsh is installed** — it provides the `dsh plugin` command entry point. This command is a **forwarder**: it knows nothing about installing packages itself and merely forwards the arguments to pnpm (the dsh runtime itself contains no package manager). Course route: in the course `.venv`, run `pip install deepseek-harness-sdk` and the `dsh` command becomes available; record the version in the deliverable (`pip show deepseek-harness-sdk`)
2. **`$env:DSH_HOME` is set to the course home** — all three changes in the table above happen inside `$DSH_HOME\profiles\<name>\`; without this variable, the installation has nowhere to land. Set it to `C:\dsh-work\dsh-home-w7` (a session-level environment variable: set it once per new terminal window; if it is not set, typing `dsh` will report `the Python runtime command requires an explicit DSH_HOME` — that wrapper deliberately does not fall back to `~/.dsh`)
3. **Node.js and pnpm are available** — **pnpm is the package manager of the Node.js world, playing the role pip plays in the Python world**: it downloads packages from the npm registry, resolves dependencies, and writes them into `node_modules` — change ① in the table above is entirely its job; `dsh plugin` only forwards arguments. The dsh runtime **does not ship with pnpm** (verified: on a machine without pnpm it reports `'pnpm' 不是内部或外部命令` and leaves diagnostic logs under `profiles/<name>/.plugin-manager/logs/`), so Node.js must be installed separately — this is the **only exception** to this course's "zero new environment additions" discipline. To install: `winget install OpenJS.NodeJS.LTS` or the msi from the official site. Students who cannot install Node.js should watch the teacher's demonstration; the remaining sections are unaffected

```powershell
node --version    # 有输出即可
pnpm --version    # 有输出即可
```

**Completion marker**: able to state in one sentence the essence of plugin installation (pnpm package installation + manifest registration) and the three disk changes; able to confirm all three prerequisites item by item (the `dsh` command is available, `$env:DSH_HOME` is set, and both `node --version` and `pnpm --version` produce output).

---

## Section 3 · Installing a Third-Party Plugin: dsh-cite

**Why install into the `web` profile**: this lab installs the plugin directly into the `web` profile used by the course — the full GUI suite; after installation, restart `dsh web` and you can see the effect in the browser, with the terminal evidence points serving as "unboxing inspection". The compression patch for `web` has long been applied in the course home (Section 1's profile patch layer), so you will not hit a compression conflict; **self-created** profiles will hit it (see the corresponding entry in "Troubleshooting" for the reason and the fix).

**Reasons for choosing this example package** (the teacher may swap the package; criteria are in Section 5): `dsh-cite` — a citation workbench plugin: it organizes a batch of DOI/BibTeX entries into directly citable references, previews and de-duplicates offline, verifies online against Crossref, generates citations in GB/T 7714 / APA / IEEE and other formats, and registers 6 `cite_*` model tools — genuinely useful for social-science PhD students writing papers, and on the same theme as this course's "AI for social science" positioning. The npm registry already publishes prebuilt artifacts (no build authorization needed for installation), MIT licensed, about 57,000 monthly downloads. Version 0.15.0 as verified on 2026-12-17. Note: online Crossref verification requires reachability to the external network; offline import/preview/de-duplication and citation generation are unaffected; no account registration or API key is needed, and the README declares no usage limits.

**Step 1: install**.

```powershell
dsh plugin --profile web add dsh-cite
```

The `web` profile already exists (the GUI recipe auto-generated on the first `dsh web`), so no new one needs to be created. If your machine already has the package installed, the command will show `Already up to date` — the evidence points below are still there, and this does not count as a failure (verified as such on the teacher's machine).

**What does this command do behind the scenes?** Section 2 gave the one-sentence essence and the three disk changes; here we break the process into four steps (the corresponding fields were all read from disk and verified on 2026-12-17; the three evidence points below are the traces left by these four steps)

1. **Install the package**: pnpm installs the package into `profiles\web\node_modules\dsh-cite\` and records an entry at the same time in the `dependencies` of the profile's own `package.json`. The `package.json` inside the package directory is this package's **manifest** — the package's "identity declaration": who I am (name/version), what I depend on (dependencies), which versions I am compatible with (engines), and **what I declare to dsh** (the `dsh` field)
2. **Read the manifest**: the CLI reads its `dsh` field
3. **Inspect the declaration**: it finds `"bundle": { "patch": "./cordis.patch.yml" }` — the passport of a **bundle package**: "I carry my own plugin-tree patch layer; please mount me into the tree"
4. **Write into bundles**: `dsh-cite` is appended to the `dsh.profile.bundles` list in the profile's own `package.json`. From then on, every time dsh starts, this layer's patch is layered onto the plugin tree in bundles order (Section 1's composition order)

Two easily confused `package.json` files:

| File | Whose manifest is it | What it declares |
|---|---|---|
| `profiles\web\package.json` | **The profile itself** (the recipe) | What ingredients are on hand (dependencies), and in what order they go into the pot (bundles) |
| `profiles\web\node_modules\dsh-cite\package.json` | **Each installed package** (the ingredient spec sheet) | `dsh.bundle` / `dsh.client` / `engines` / its own dependencies |

**The fork happens at step 3**: a package whose manifest has no `dsh.bundle` declaration goes through only step 1 — it lies in node_modules as an ordinary dependency, the CLI prints a one-time warning, nothing is written into bundles, and its layer never appears in the plugin tree. This is the mechanistic root of "installed ≠ mounted".

**Step 2: verify that "installed = mounted"** (three evidence points, all verified):

1. **The bundles list is automatically appended**: open `C:\dsh-work\dsh-home-w7\profiles\web\package.json` — `dsh-cite` appears in `dependencies` (step 1 of the four steps), and the `dsh.profile.bundles` list has been automatically appended by the CLI (step 4; verified result based on the web template: `["@deepseek-ai/dsh-base", "@deepseek-ai/dsh-web-app", "dsh-cite"]`). The boundary between "installed ≠ mounted" is exactly whether this append exists (see the fork point in the four steps above for the mechanism)
2. **A new layer appears in the plugin tree** (main path: ask the agent in the GUI — the same "auditing the agent with the agent" as in Section 1):

Send in a GUI session:

> Run `C:\haichao\teaching\2026-fall\.venv\Scripts\dsh.exe --profile web --dump-config` and list me all the layer headings starting with `# == ` in the output.

Expected: `# == dsh-cite` appears in the list of layer headings (the rest are official layers such as base and web-app).

**What does this command mean?** (a three-part breakdown):

| Part | Meaning | Note |
|---|---|---|
| `.\.venv\Scripts\dsh.exe` | The dsh wrapper executable dropped into `.venv\Scripts\` when dsh was installed (a neighbor of `python.exe`) | `.\` is a relative path: to run it yourself you must be at the repository root `C:\haichao\teaching\2026-fall`; to let the agent run it, give an absolute path |
| `--profile web` | Compose the plugin tree using the GUI recipe (that list at `$DSH_HOME\profiles\web\`) | This is the same list you have been installing packages into throughout these sections; the prerequisite is that `$env:DSH_HOME` is set (Section 2) |
| `--dump-config` | Compose the plugin tree → print the whole tree's YAML to the terminal → exit | **Read-only diagnostic**: does not start a service, modifies no files, does not affect running instances; can be run repeatedly with no restart needed |

If the agent says it cannot find the command or environment, fall back to running it yourself in the terminal (verified working; filter it to avoid flooding the screen):

```powershell
.\.venv\Scripts\dsh.exe --profile web --dump-config | Select-String "^# == " | ForEach-Object { $_.Line } | Select-Object -Unique   # 只列层标题
```

3. **See it in the browser after restarting**: restart `dsh web` (the plugin tree is composed once at startup, with no hot reload — installing a plugin requires a restart), then open the token-bearing address in the browser. dsh-cite's manifest declares `dsh.client.platform: web`, so the citation workbench UI components are injected into the settings page/sidebar (verified on the teacher's machine: the web plugin tree contains the dsh-cite layer, and the citation-library data actually lands at `home\data\dsh-cite\library.json`). In a GUI session you can also have the agent call its `cite_*` tools (e.g., `cite_health` to check Crossref connectivity — requires external network reachability).

**Note (real noise encountered in testing)**: third-party packages may carry peer-dependency warnings — for some packages, pnpm prints `[WARN] Issues with peer dependencies found` during installation. A warning is not a failure: as long as all three evidence points above are present, the installation succeeded. This installation of dsh-cite was verified clean with no warnings at all (it declares no peerDependencies). When unsure, check the diagnostic log pnpm.log under `profiles\web\.plugin-manager\logs\`.

**Step 3: uninstall**.

```powershell
dsh plugin --profile web remove dsh-cite    # 依赖与对应的层一起移除（实测验证：卸载后 package.json 的 dependencies 清空、bundles 缩回原样，--dump-config 里 dsh-cite 层消失）
```

**Completion marker**: able to recite the four-step black box of `dsh plugin add` and point out at which step the "installed ≠ mounted" fork occurs; able to point at `package.json` and the `--dump-config` output and say what "installed" and "mounted" correspond to respectively; able to find dsh-cite's effect in the browser.

> **Want to write a plugin yourself?** Section 4's ecosystem-gap survey (no ready-made plugin exists for social simulation) points exactly in this direction.

---

## Section 4 · Plugin Discovery and the Self-Check Workflow

The packages installed in class were teacher-specified; for after-class self-service plugin hunting, the discovery channels and the "pre-installation verification" are equally important.

**Discovery channels** (two, of different natures):

| Channel | Data source | Scale (2026-12-17) | Added value |
|---|---|---|---|
| awesome-dsh-plugin.com | npm directory | 15,841 entries | Each entry carries a **capability scan** tag (fs-write/network, etc.) and red-line alerts |
| dshfind.com | Public repositories scraped from the GitHub topic `dsh-plugin` | 39,872 entries, 24,274 authors | S/A/B/C ratings, sorting by stars/downloads; also a **Cordis paper deep-read** column (recommended reading for those who want to go deep into the plugin mechanism) |

The teacher machine's `web` profile has the official `@deepseek-ai/dsh-experimental-plugin-market-bundle` mounted (an experimental plugin-market bundle), but **do not rely on it in the GUI to browse the market or add index sources**: after the market fetches an index, it must dispatch a worker thread to parse it, and the sealed SDK runtime cannot load that worker (it reports `Cannot find module ...worker.cjs`; see the "Troubleshooting" section at the end for details). For plugin discovery, use the two directory sites in the table above (open them directly in the browser); for installation, use `dsh plugin add`.

**Three limitations — why "listed ≠ trustworthy"**:

1. **Low bar for being listed**: dshfind only requires that you tag your own repository with the `dsh-plugin` topic — inclusion is a scraping result, not a review verdict
2. **GitHub repository ≠ npm package**: some packages on these sites are not published to npm, and the `dsh plugin add <name>` the page gives you will 404; installing via git then runs into Section 5's red line 2 (`allowBuilds` authorization + committing the hash)
3. **Rating ≠ security audit**: S/A/B/C is a community signal; real capability red lines require looking at the directory site's capability scan (e.g., a package flagged `uses plaintext http:// ...`) and reading the source code yourself to confirm

**Pre-installation verification workflow** (the operationalization of red line 5, three steps):

1. **Existence**: check both `registry.npmjs.org/<package-name>` and the claimed GitHub repository — **both channels must be checked**
2. **Health**: monthly downloads, version iteration history, stars/forks, the directory site's capability-scan tags
3. **Read the source**: README + the `package.json` manifest (whether it declares `dsh.bundle`, the `engines` range, the dependency list)

**Live example (verified 2026-12-17)**: `dsh-social-simulation` — several SEO "plugin directory" sites list it as a "million-agent social simulation" plugin, but the npm registry returns 404, the claimed GitHub repository returns 404 (the author account exists; 33 public repositories were scanned one by one and this repository is not among them), and the 15,841-entry awesome-dsh-plugin directory has no such entry either — **a typical fabricated package**: directory sites fabricate entries, and AI answers pass the citation along. Installing it as listed would only hit a 404.

**Ecosystem-gap survey** (also a demonstration of "research opportunity identification"): npm keyword search, the 15,841 entries of awesome-dsh-plugin, the 39,872 entries of dshfind — all three pools scanned in full, and there is **no** Schelling/segregation/ABM/information-propagation/group-polarization plugin. The social-simulation direction is a blank in the dsh ecosystem — which is exactly why the course has you write one yourself: a self-made plugin is an exclusive asset.

**Completion marker**: able to state the data source and the difference between the two discovery channels; able to run the existence-verification workflow for any package name.

---

## Section 5 · Mechanism Summary and Security Red Lines

**Mechanism summary** (read after finishing the lab; every sentence has empirical backing above):

- `dsh plugin --profile <name> <pnpm subcommand>` = forwarding to pnpm inside the profile directory; when the profile does not exist, it is automatically created on top of base (the `web` used in this lab already exists)
- The four-step black box of `add`: **install the package into node_modules → read the package's manifest → inspect the `dsh.bundle` declaration → append into the profile's bundles** (full breakdown in Section 3); a package without a `dsh.bundle` declaration goes through only the first step — the mechanistic root of "installed ≠ mounted"
- Only **bundle packages** (packages whose manifest declares `dsh.bundle` and carry their own patch configuration layer) are automatically appended by the CLI into `dsh.profile.bundles` and participate in plugin-tree composition; packages without the declaration are just ordinary dependencies (one-time warning, not activated)
- After installation you **must restart** dsh for it to take effect (the plugin tree is composed once at startup, with no hot reload); local-path installation goes through pnpm link — change the code, restart, and it takes effect with no reinstall needed
- To verify mounting, always use `--dump-config` to look at the layers (`# == <package-name>`); the main path is to have the agent run it for you in the GUI (Section 3, evidence point 2) — it is a read-only diagnostic in an independent child process, with no need to restart running instances
- A plugin's contributed patch layer sits above the bundle layer and below the profile user patch layer (see Section 1 for the full four-layer order)

**Security red lines**:

1. **Third-party plugins have the same privileges as first-party plugins** — supply-chain risk exists. In class, install only teacher-specified packages; before picking any personally after class, read through its GitHub repository first
2. **Installing from git = allowing someone else's code to execute on your machine**: a git install pulls source code rather than build artifacts and requires the package's `prepare` build script to run, which pnpm ≥10 rejects by default — the first `add` will fail and prompt you to write `allowBuilds: <package-name>: true` in the profile's `pnpm-workspace.yaml` to authorize it. **What this step authorizes is "this package's code runs on your machine during installation", and it is outside any of the agent's sandboxes**. Authorize only packages whose source code you trust, and lock the commit (`github:author/repo#<commit-hash>`) to prevent later pushes from silently changing what actually runs. Prebuilt packages already published to npm (such as dsh-cite in this lab — pure prebuilt artifacts, with no postinstall/prepare scripts) do not have this hurdle — which is also why the course prefers the npm channel when choosing packages
3. **Version gating**: the official tutorial recommends that bundle packages use an `engines.dsh` SemVer range to declare the supported dsh versions, checked at installation and startup (this lab's package declares `>=0.2.2-rc.3`, verified passing under 0.3.0rc2). But engines declarations are not all enforced — this package also declares `engines.node: ^22.19.0 || >=24.0.0`, while the course machine's Node is v22.16.0 (below the declared range); pnpm did not block it and it runs as usual: do not treat the declared ranges as uniformly enforced, nor as mere decoration — go by the actual errors at installation and startup. The developer preview iterates quickly; version compatibility between plugins and dsh should be judged by the errors at installation time — errors are information too; record them in the deliverable
4. **Record in the deliverable**: the package name + version number installed (available via `pnpm list --profile` or in package.json), the warnings encountered and how they were handled
5. **Plugin names may be fabricated**: AI answers and SEO "plugin directory" sites list packages that do not exist (see the live example in Section 4). Before installing any third-party package, verify its existence on the two authoritative channels first: `registry.npmjs.org/<package-name>` and the GitHub repository

**End-of-lab cleanup** (run before leaving; the web profile directory itself is not deleted):

```powershell
dsh plugin --profile web remove dsh-cite
```

**Completion marker (whole lab)**: able to independently complete the full flow "install a third-party plugin → verify the three evidence points → see the effect in the browser → uninstall"; able to explain the condition under which bundles are automatically appended; able to state the exact semantics of the `allowBuilds` authorization when installing from git; able to run the existence-verification workflow for any package name.

---

## Troubleshooting

- **`'pnpm' 不是内部或外部命令`** → Node.js is not installed or not on PATH; install it and reopen the terminal. Watching the teacher's demonstration also works
- **`dsh: the Python runtime command requires an explicit DSH_HOME`** → the current terminal has no `$env:DSH_HOME` set; set it to the course home (`C:\dsh-work\dsh-home-w7`) and run again (Section 2). This wrapper deliberately does not fall back to `~/.dsh`
- **Installation rejected with `Cannot validate installed package ... SyntaxError`** → most likely a BOM header; save as UTF-8 without BOM using VS Code / Cursor
- **After installation, `--dump-config` shows no new layer** → check whether the CLI printed the one-time "no layer activated" warning — that means the package does not declare `dsh.bundle` and is just an ordinary dependency; confirm you installed a bundle package
- **Startup reports a compression conflict** (`uses .jsonl, but this backend is configured for compression "zstd"`) → you **self-created** a profile: patches do not inherit across profiles, and the course home pinned `compression: none` only for web/sdk (sdk-minimal's default is already none, so no pin is needed). Write it again in the new profile's `cordis.patch.yml` (config is replaced wholesale, so it must be written together with root): `- id: session-persistence-jsonl` / `config:` / `root: !!js dshHomePath('sessions')` / `compression: none`. Running this lab on the course `web` profile will not hit this
- **The agent in the GUI cannot run `dsh.exe` / says it cannot find the command** → ① give the absolute path `C:\haichao\teaching\2026-fall\.venv\Scripts\dsh.exe` (the agent's working directory may not be at the repository root); ② confirm `$env:DSH_HOME` is set (Section 2); ③ if it still fails, run it yourself in the terminal and paste the output to the agent for interpretation
- **Port already in use `EADDRINUSE`** → an orphaned child process from a previous startup is still alive (on Windows, `dsh.exe` is only a launcher shell; killing the shell may leave orphaned child processes still holding the port): use `Get-NetTCPConnection -State Listen -LocalPort <port>` to find the process actually holding the port, then kill it
- **The GUI plugin market's "Add index source" reports `Could not fetch <index address>: Cannot find module '…\dsh-plugin-market\lib\worker.cjs'`** → a compatibility break in the sealed SDK runtime: after the market fetches an index, it must dispatch a worker thread to parse it (`new Worker` points to the package's `lib/worker.cjs`, with the path derived from `import.meta.url`), but in the sealed runtime all modules live under the virtual snapshot `C:\snapshot\…`, and the worker thread cannot load this `.cjs` → error, **not caused by anything you did**. **Remedy**: the course home has already emptied the `indexes` of plugin-market in the web profile (to avoid automatically fetching the index and re-triggering after a restart); do plugin discovery via the directory sites in this section and installation via `dsh plugin add` — do not add index sources in the GUI market
- Pitfalls related to plugin **development** (tool-registration errors, the agent not finding custom tools, code changes not taking effect) → outside the scope of this document: this document only covers the installation, verification, and use of third-party plugins
- If you get stuck → ask AI (attach the error) → help from classmates → raise your hand for the teacher