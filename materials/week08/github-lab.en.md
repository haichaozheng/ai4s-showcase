# W8 GitHub Basics Lab: Push Your Personal Research Toolkit Repository to GitHub

> Who: complete after class (~40 minutes).  
> Prerequisites: ① a GitHub account (if you don't have one, register for free at github.com — it takes two minutes; if you logged in with a GitHub account when installing Cursor in W1, you already have one); ② a computer with internet access. Git not installed? No problem — Section 1 below walks you through installing it from scratch.  
> Total time ~40 minutes (about 10 minutes of which is installing git).

---

## 0. git and GitHub in Three Sentences

- **git**: "time machine" software installed on your computer. `commit` = create a save point, so you can roll back anytime you break something.
- **GitHub**: a cloud website for storing git repositories. `push` = sync your local save points to the cloud, so your code is never lost and can be shared.
- How they relate: git is recorded on **your computer** (works offline); GitHub lives **in the cloud** (needs network).

> Analogy: git is the save-game feature in a video game; GitHub is the cloud-save service. This lesson walks you through making your first save and syncing it to the cloud.

> Extra significance for research: a `commit` is a **version snapshot** of your research tools — when you write your paper in W9, "where did this code come from, which version produced this result, what was changed" is all recorded here. This is exactly the first discipline of reproducible computational research (Sandve et al. 2013, *Ten Simple Rules for Reproducible Computational Research*, W9 reference resources), and it is where this course's main theme of "leave a trace for every call, fully auditable" lands at the tooling layer.

---

## 1. Install git (If Already Installed, Skip to Section 2)

### 1.1 Have I Installed git?

First, check: press the `Win` key (the key at the bottom-left of your keyboard with the Windows logo) → just type `powershell` → press Enter. A blue (or black) window opens — this is the "terminal"; from now on, you type all commands here. Type on the keyboard:

```text
git --version
```

Press Enter. Two possible outcomes:

- It prints a version number, like `git version 2.47.1` → **already installed — skip straight to Section 2**;
- It shows "git : 无法将…项识别为 cmdlet…" ("git: The term … is not recognized as a cmdlet…") or "不是内部或外部命令" ("is not recognized as an internal or external command") → not installed; continue below.

### 1.2 Download the Installer

**First choice: the official site**

1. In a browser (Edge or Chrome, either works), open: <https://git-scm.com/download/win>
2. The page will **start downloading automatically** (look for a download progress indicator in the top-right of the browser); if it doesn't start automatically, find **Click here to download** on the page and click it
3. You'll get a file named like `Git-2.47.1-64-bit.exe` (~60 MB) in your "Downloads" folder

**Official site won't open / download too slow? Use a domestic mirror (identical content)**

1. Open: <https://npmmirror.com/mirrors/git-for-windows/>
2. The page is a list of version-number folders; open the **topmost (newest) version number** (e.g. `v2.47.1.windows.1/`)
3. The folder contains many files; find the one whose filename satisfies two conditions: ① ends with `-64-bit.exe`; ② does not contain words like `Portable`, `rc`, or `silent` in the middle. For example `Git-2.47.1-64-bit.exe` — click it to download

### 1.3 Install (Accept All Defaults)

1. Double-click `Git-2.47.1-64-bit.exe` in your "Downloads" folder; Windows asks "Do you want to allow this app to make changes?" → click **Yes**
2. About 10 installation windows will pop up in a row — **for every one of them, just click Next / Install / Finish**, keep all defaults, and you **do not need to understand any of the options** (those options are for advanced users to tweak; the defaults are perfectly sufficient for this course)
3. On the last window click **Finish**; installation is complete

### 1.4 Verify (Critical Step — Don't Skip)

**Close the terminal window you just used and open a new one** (Start menu → type `powershell` → Enter).

> Why you must reopen: the old window was opened **before** git was installed, so it doesn't know about the newly installed program; only a freshly opened window can find git. This is the reason many people "still get errors after installing".

In the new terminal, type again:

```text
git --version
```

If it prints a version number → installation succeeded, go to Section 2. If you still get an error → send a screenshot of the error to the course group chat.

---

## 2. One-Time Setup (Do This Once for the Whole Computer)

**If you haven't opened the terminal yet**: press the `Win` key → just type `powershell` → Enter (that's the blue window from Section 1.1). First verify git is installed:

```text
git --version
```

If it prints a version number (like `git version 2.47.1`), continue. If it says "不是内部或外部命令" ("is not recognized as an internal or external command") → go back to Section 1 and install git.

> Rules for typing commands (a must-read for beginners):
>
> - One command per line; it only runs when you press **Enter**;
> - `--` is two hyphens, not one long dash; something starting with `-` is a **single** hyphen;
> - Use English quotes `"..."`; keeping your input method in English mode is the least painful option;
> - Typos won't blow up your computer — at worst you get a line of red text, and you just fix it per the quick-reference table in Section 7.

Then configure your identity (**once per computer**; after that it's shared by all projects):

```text
git config --global user.name "张三"
git config --global user.email "zhangsan@example.com"
```

Meaning: this stamps a "signature" on every commit made on this computer. The two lines have different rules — don't get them wrong:

| Setting | What to enter | Why |
|---|---|---|
| `user.name` | Your real name or a fixed nickname (free-form; git doesn't verify it) | It appears publicly in the commit history, so your teacher and classmates use it to recognize "this was written by you" |
| `user.email` | **The email registered with your GitHub account** (if you forgot where to find it: GitHub website → avatar in the top-right → Settings → Emails) | GitHub matches commits by email: if it matches, the commit is linked to your avatar and contribution green squares; if not, you show up as a gray anonymous author |

Don't want to expose your real email? Use the privacy email GitHub gives you (also on the Settings → Emails page, shaped like `12345+username@users.noreply.github.com`) — the effect is exactly the same.

Check that the setup succeeded (it will print the name and email you just entered):

```text
git config --global user.name
git config --global user.email
```

---

## 3. Create Your Personal Tool Repository: individual-project-<English Name of Your Tool> (I Use paper-search Here)

From today, this repository is the starting point of your **personal research toolkit** — the search, gap-analysis, hypothesis-generation, agent, and other tools you design across W4–W8 all go into this repository going forward; you submit Milestone 2 (W8) with it, and in W9 you complete toolkit integration and publication on top of it. We start from the smallest possible shape (just a README), get the whole flow working first, and add content gradually later.

**⚠️ Note: you must create a new folder** — don't use your Desktop directly, don't use an existing folder, and don't scatter files in the root of the C: drive. A git repository must live in a folder that belongs to it (repository = this folder + everything inside it); create a clean one now, and put all of the project's files in it from now on.

**Where to create it? Put everything in the root of the C: drive** (the whole class uses the same path, avoiding pitfalls like the Desktop being redirected by OneDrive or a username containing Chinese characters):

1. Open "File Explorer" (`Win + E`) → click **This PC** on the left → double-click **Local Disk (C:)**
2. Right-click an empty area on the C: drive → New → Folder → name it `individual-project-your-tool-english-name` (**replace "your tool english name" with the English abbreviation of your own tool**; the teacher's example is `individual-project-paper-search`. Naming rule: **pure English lowercase + digits, joined with hyphens** — this is the golden rule for folder naming; Chinese characters and spaces can cause problems in all kinds of tools later)
3. Enter that folder → right-click → New → Text Document → name it `README.md` (if warned that changing the extension is risky, click "Yes"; if you can only create `README.txt`, go to "View" at the top of Explorer → check "File name extensions", then rename)

Open `README.md` with Notepad (right-click → Open with → Notepad), write one line, and save:

```text
我的第一个 GitHub 仓库
```

> `README.md` is the "face" of your repository: when others open your GitHub repository, this is the first thing they see.

---

## 4. Six Steps to Push Your Project to GitHub

**First, use the terminal to enter the project folder** — here's a trick with zero path headaches:

> **Tip (recommended)**: in Explorer, open the `individual-project-paper-search` folder → click the **address bar** at the top → type `powershell` → Enter. A terminal will pop up **already located in that folder** — you don't even need to type `cd`.

If the terminal is already open, use `cd` (change directory — enter a folder). Since the whole class creates projects in the root of the C: drive, you can copy the command directly:

```text
cd C:\individual-project-paper-search
```

> - If it says "path not found": go back to Section 3 and confirm the folder really is in the root of the C: drive and the spelling matches;
> - You can also copy the path from the Explorer address bar and paste it after `cd` (safer to wrap the path in English quotes: `cd "C:\individual-project-paper-search"`).

**Every command from here on must be typed inside this folder** — whichever folder you run `git init` in becomes the repository. When you're unsure which folder you're in, type `pwd` (print working directory — prints the current folder path) at any time to check; the end of the output should be `individual-project-paper-search`.

### Step ①: Turn the Folder into a Repository

```text
git init
```

Meaning: creates a hidden `.git` directory inside the current folder. From now on this folder is a git repository, and git starts recording every change inside it. **It only "starts the ledger" — nothing is uploaded.**

```text
git branch -M main
```

Meaning: renames the current branch to `main` (`-M` = force rename). Think of a branch as "the name of a timeline"; different computers may default to `master` or `main`, and standardizing on `main` ensures the final `push` step doesn't error. Just copy it — no need to dive into the theory.

### Step ②: Write .gitignore — Declare Which Files Never Enter the Repository

With an editor (Notepad / VS Code / Cursor, any works), create a new file `.gitignore` in the project folder with three lines:

```text
.env
.venv/
__pycache__/
```

Meaning: `.env` holds secrets (leaking it = someone spends your API quota), `.venv/` is the virtual environment (just regenerate it on a different machine), and `__pycache__/` is cache — if these three end up in the repository, at best they waste space, at worst your secrets leak.

> The project is just starting and doesn't have these three things yet, but build the habit: **right after every** `git init`, **immediately create** the `.gitignore`. As soon as `.env` or `.venv` appears in the project, it becomes useful right away.

### Step ③: Verify the Secrets Are Really Blocked

```text
git status
```

Meaning: check "what's the status right now" — which files changed, which aren't tracked by git yet. **This command has no side effects and can be run at any time** — it's the command you'll use most from now on.

After typing it you'll see output like this:

```text
On branch main
Untracked files:
  (use "git add <file>..." to include in what will be committed)
        README.md
nothing added to commit but untracked files present
```

**What does "Untracked files" mean?** — "git sees this file, but it's not yet on git's management list."

> Analogy: the repository is a **library**, and git is the **librarian**. `git init` merely hires the librarian; the library is empty. `README.md` is like a book someone left at the door — the librarian **sees it** (lists it under Untracked files to remind you) but hasn't **registered it in the catalog** yet. Only when you run `git add` + `git commit` does the book get formally cataloged and shelved; from then on it is "tracked" — every time it's modified, the librarian notices and reports "modified" in `git status`.

Remember it in one line: **Untracked = git sees it but doesn't manage it yet; only after add + commit does it fall under git's management.**

> Get to know two other common states while you're here (you'll see them every day from now on):
>
> - **modified**: a tracked file has been changed by you and hasn't been re-saved yet;
> - Not listed = no changes compared to the last save point (clean).

Later, when your real project has a `.env`, you'll use this command to verify: **if you don't see `.env` in the list, your keys are safe** (`.gitignore` has made it completely invisible — ignored files don't even appear under Untracked, like a book stamped with a "not collected by this library" label).

### Step ④: Commit (Two Steps: First Select, Then Package)

```text
git add .
```

Meaning: puts all changes in the current folder into the "staging area" — equivalent to **checking off** "which files to save this time". `.` = everything; later you can also `git add README.md` to check off just one.

```text
git commit -m "第一版：我的第一个 GitHub 项目"
```

Meaning: **packages the staging area into one save point**. What's in the quotes after `-m` is the description of this version, written for your future self ("what did I do in this version"). **The commit happens only on your computer — nothing is uploaded.**

**What exactly is the difference between add and commit? Why does saving require two commands?**

> Continuing the library analogy: `add` is **putting books into the shopping cart**, and `commit` is **checking out all the books in the cart and shelving them in one go**.
>
> - Only `add`, no `commit`: the books sit in the cart; the library (history record) doesn't have them yet — if you change your mind at this point, just empty the cart, and nobody ever knows;
> - Only `commit`, no `add`: pointless — the cart is empty, you checked out nothing (in practice it will tell you "nothing to commit");
> - `add` → `commit`: this cartful of books is formally registered and shelved, and one entry is added to the history record.

| | `git add` | `git commit` |
|---|---|---|
| What it does | **Select**: pick the changes to save this time | **Package**: freeze the selected changes into one save point |
| What it changes | Only the "staging area" (the cart) | Writes into the "history record" (formally shelved) |
| Can you back out | Anytime — just add again to overwrite | It's now history, but you can commit a new version to supersede it |
| Where it lives | —— | **Your local computer** (works offline too) |

Why does git deliberately split this into two steps (design rationale — just know it exists): so that **each save point contains only one coherent set of changes** — for example, you changed 3 files, 2 of them bug fixes and 1 a new feature: you can `add` those 2 and commit "fix xx bug" first, then `add` the remaining 1 and commit "add xx feature". The history stays clear and readable.

> It's fine if you can't remember all this at this stage. **First build the muscle memory: after editing files →** `git add .` **→** `git commit -m "message"` **— the two-hit combo.**

Success signal: the terminal prints something like `1 file changed, 1 insertion(+)` along with your signature.

### Step ⑤: Create an Empty Repository on the GitHub Website

Open <https://github.com/new> in a browser (or, after logging into GitHub, click the `+` icon in the top-right → **New repository**), and fill in each item:

- **Repository name**: enter `individual-project-paper-search` (same name as the folder — easier to recognize)
- **Public / Private**: the default Public is fine — it's the least hassle when you integrate the toolkit and publish the repository in W9; keeping it private for now is also fine, and you can change it anytime
- **Keep everything else at the defaults**; special reminder: **do not** check "Add a README file" at the bottom of the page (we already have one locally — checking it will cause a conflict in Step ⑥)
- Scroll to the bottom of the page and click the green **Create repository** button

After creation the page shows a list of commands — **don't copy them yet**; use our Step ⑥ below instead (same content, but we explain each one).

### Step ⑥: Register the Remote Address, Then Upload

First copy your repository URL: on the repository page you just created, find the field labeled **HTTPS** and click the copy icon on the right (or manually select the whole string starting with `https://github.com/` and ending with `.git` and copy it). Then go back to the terminal and replace the URL in the command below with your own:

```text
git remote add origin https://github.com/你的用户名/individual-project-paper-search.git
```

(Replace 你的用户名 with your GitHub username.)

Meaning: **register** the address of the remote repository. `origin` is the alias given to this URL (the worldwide convention is to call it origin), so you never have to type the long URL again. **This only registers — nothing is uploaded.**

```text
git push -u origin main
```

Meaning: **actually upload** — send all save points on your local `main` branch to `origin`. `-u` = remember this association, so **future uploads only require** `git push`, without the extra arguments.

> ⚠️ **The first push will pop open a browser asking you to log in to GitHub — this is normal**; logging in completes the authentication. If your account has two-factor authentication enabled, enter a verification code once as prompted. After one login the system remembers the credentials, and every subsequent `git push` passes silently without any popup.

---

## 5. Verification: See Your Repository

After a successful push, refresh your GitHub repository page (`https://github.com/你的用户名/individual-project-paper-search`, replacing 你的用户名 with your GitHub username):

✅ **You can see**: `README.md`, `.gitignore`  
✅ **You can open** README.md and see the line you wrote

**Congratulations — you have published a project to GitHub.** Click the commits link at the top of the repository page to see your first commit and your signature.

---

## 6. Another Round: Experience the "Daily Loop"

Day-to-day development is a three-step loop: edit files → save → upload. Try it now:

1. Open `README.md`, add a line (for example: `我在学 AI 辅助社科研究课，这里是我个人科研工具栈的仓库` — "I'm taking the AI-assisted social-science research course; this is the repository of my personal research toolkit"), and save;
2. In the terminal (still in the project folder):

```text
git status
git add .
git commit -m "更新 README：加了自我介绍"
git push
```

3. Refresh the GitHub page — the new content is up, and commits now has a second entry.

> This time `git push` doesn't carry `-u origin main` — the `-u` from Step ⑥ already remembered the association. This is the motion you'll repeat every day from now on.

---

## 7. Common Error Quick Reference

| Symptom | Cause | Fix |
|---|---|---|
| `git: command not found` / "不是内部或外部命令" ("is not recognized as an internal or external command") | git not installed, or terminal not reopened after installing | Go back to Section 1 to install git; after installing, **open a new terminal** and try again |
| `Please tell me who you are` | You didn't do the identity setup in Section 2 | Go back to Section 2 and do the two `git config` lines |
| `error: src refspec main does not match any` | No local main branch when pushing | You missed `git branch -M main` — run it, then push again |
| `fatal: remote origin already exists` | origin was already registered (you ran the first line of Step ⑥ twice) | Ignore it and jump straight to the push step |
| push pops open a browser login | **Normal behavior**, not an error | Just log in to GitHub; it won't pop up again |
| push reports `Authentication failed` | Wrong password/account at login | Retry in the popup; if it still fails, ask the teacher |
| GitHub page doesn't show the new content | The push didn't succeed, or you didn't refresh the page | Refresh first; then check whether the terminal push showed an error |
| Repository created with the wrong name / want to change public-private | A slip of the hand | On the repository page's Settings you can rename it or change visibility, or delete and recreate (a 30-second job) |

---

## 8. After Class: Enrich Your Toolkit Repository (Complete After Class)

The repository you built in class right now has only a one-line README — it's the starting point of your personal research toolkit. After class, enrich it into a real toolkit repository:

- **Rewrite `README.md`**: state clearly what your project is, what problem it solves, and how to run it (three to five lines the first time is fine; update it with each version later);
- **Put your self-built tools into the repository**: Milestone 2 requires that **at least 2 of the tools in the toolkit are ones you designed yourself** — collect the tools you designed in W4–W8 (literature search, gap identification, hypothesis generation, agent scripts/skills, etc.) into the repository (top-level directory or a `tools/` subdirectory; one folder per tool + its own README explaining "what problem it solves and how to run it"); the scripts you practiced with in `ai4s-my-project` since W1 can also be moved in;
- **Add `requirements.txt`**: once your project uses third-party packages (e.g. pandas, openai), run `python -m pip freeze > requirements.txt` in the terminal of your project environment to generate it — the reproducibility of your toolkit depends on it, and the W9 reproducibility-package completeness checklist will use it;
- `.gitignore` was already created in class — when your project gets a `.env` (real keys), it will **start truly protecting you**;
- For every file you add, run through the daily loop from Section 6 (status → add → commit → push);
- **Verification criterion: `.env` is not visible on the repository page** (and not visible in `git status` either).

The second time will be much faster — because the flow is already growing into your hands.

---

## 9. Efficiency: Running git Commands with Cursor / OpenCode (Optional)

All the git commands so far were typed in a **standalone terminal** (PowerShell). In day-to-day development, it's more common to type them directly **inside the code editor** — no more switching back and forth between "the window where you write code" and "the window where you type commands". Two common approaches:

### 9.1 Cursor: The Editor's Built-in Terminal

[Cursor](https://cursor.com) is the AI code editor recommended for this course (you've been using it since W1). The git commands don't change by a single character — you just type them in a different place:

1. **Open the project folder**: Cursor → `File → Open Folder` → select your `individual-project-paper-search` folder;
2. **Open the built-in terminal**: shortcut <kbd>Ctrl</kbd> + <kbd>`</kbd> (the key below Esc), or the menu `View → Terminal` — the terminal automatically lands in the project folder, saving even the `cd`;
3. **Type the commands**: all the commands from Sections 4 and 6 of this course (`git status`, `git add .`, `git commit -m "..."`, `git push`, …) work exactly as-is, with exactly the same effect.

### 9.2 Let AI Do It for You: Cursor Agent and OpenCode

AI coding tools can **type commands for you and explain the output** — you give instructions in natural language, and it executes them:

- **Cursor**: press <kbd>Ctrl</kbd> + <kbd>L</kbd> to open the AI chat (Agent mode) and just say "commit and push my current changes for me" — it will list the commands it's going to run and execute them after you confirm;
- **OpenCode**: open a terminal in the project folder, type `opencode` and press Enter to enter the chat interface; you can likewise just say "commit and push my current changes for me" — every command is displayed for your confirmation before it runs.

| Approach | Best for | Note |
|---|---|---|
| Standalone PowerShell (this course's default) | Following along in class, building fundamentals | You type the commands yourself — deepest understanding |
| Cursor's built-in terminal | Day-to-day development, committing as you code | Same commands, just a different window |
| Cursor Agent / OpenCode | Boosting efficiency once you know the flow, troubleshooting errors | **Glance at every command before confirming it** |

### 9.3 Three Rules of Use (Important)

1. **Manual first, AI later**: the course requires that you can walk through the six steps in Section 4 on your own — AI is a crutch, not a wheelchair. Keep typing by hand for the first few weeks; only let AI do it for you once the muscle memory has formed;
2. **AI asks for confirmation before executing — that's your checkpoint**: when a command is displayed, spend two seconds understanding it — confirm only if it's what you want. For anything you don't understand, first ask AI to explain it in one sentence;
3. **Pay extra attention to dangerous commands**: when you see words like `push --force` (force-overwrite the cloud), `reset --hard` (discard local changes), or `rm` (delete files), you must ask for a clear explanation before allowing it. Everyday commands like `status`, `add`, `commit`, and `push` are fine to confirm freely.

> Remember it in one line: **no matter who types them (you, Cursor, or OpenCode), the git commands themselves are exactly the same** — what changes is only "the hand on the keyboard". Tools amplify the speed of people who already know how to walk.

---

## Appendix: The 7 Commands of This Lesson (Quick Reference Card)

| Command | One-line meaning | Frequency |
|---|---|---|
| `git config --global user.name/email` | Stamp your signature | Once per computer |
| `git init` | Turn a folder into a repository (start the ledger; no upload) | Once per project |
| `git branch -M main` | Standardize the branch name to main | Once per project |
| `git status` | Check the current state (no side effects; run anytime) | Every day |
| `git add .` | Check off the files to save this time | Before every save |
| `git commit -m "说明"` | Package into one save point (local only) | Every save |
| `git push` | Upload your save points to GitHub | After every save |

The main line: `add` **select →** `commit` **save (local; works offline) →** `push` **upload (cloud; needs network)**.