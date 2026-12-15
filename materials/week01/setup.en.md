# W1 Environment Setup: Python + Cursor + opencode

> Audience: AI4S course, Week 1, social-science PhD students.  
> Goal: a Python that can run research scripts on your computer, Cursor that can find it, and opencode that can take over the workflow inside a project.  
> Prior assumptions: you have some Python basics and experience using LLMs. This document only sets up the environment; it does not teach syntax.

One standard setup for the whole course: **official Python 3.13 + a project-local `.venv` + Cursor (editor) + opencode (command-line AI assistant)**. We do not use Anaconda as the default path, and there is no Trae fallback.

---

## Part 1: Install Python 3.13

The whole class standardizes on **3.13.x (the latest patch of that series)**. The big button on the official homepage now says 3.14 — **do not click it**: several finance/social-science data packages and cloud images later in the course are still easiest on 3.13. Do not install anything below 3.11.

### 1.1 Download and install

1. Open the [Python 3.13 release page](https://www.python.org/downloads/) and find the Windows installer (64-bit) for **3.13**. Do not pick the embeddable package, and do not pick free-threaded (anything with a `t` in the name).
2. Run the installer, **be sure to check** `Add python.exe to PATH`, then click Install Now.
3. On Mac, install 3.13 the same way; verify with `python3 --version`.

### 1.2 Acceptance check

After closing the installer, open PowerShell (Windows) or Terminal (Mac) and type:

```text
python --version
pip --version
```

You should see `Python 3.13.x` and a line showing the pip version.

**Common Windows trap**: typing `python` opens the Microsoft Store. Go to Settings → Apps → Advanced app settings → App execution aliases, turn off both the `python.exe` and `python3.exe` switches, then reopen the terminal and try again.

**If you already have Anaconda installed**: do not uninstall it. In this course, select the official 3.13 in your IDE and never use `base`. If `python` in the terminal always lands on Anaconda 3.9, run:

```text
conda config --set auto_activate_base false
```

Close all terminals, then open a new one. Acceptance: `python --version` shows 3.13, or `py -3.13 --version` confirms 3.13 is still there.

**One-line acceptance test**: this step only passes if `python --version` prints 3.13. Take a screenshot of that line for your environment record.

---

## Part 2: Install Cursor and Select Python

[Cursor](https://cursor.com/cn) is a VS Code–based AI-first editor; it is our main demo tool in class. It **does not bundle Python** — if you install only Cursor and not Python, the AI can write code but clicking "Run" immediately reports a missing interpreter.

### 2.1 Install and sign in

1. Open [https://cursor.com/cn](https://cursor.com/cn), download and install.
2. Sign in on first launch (a Google / GitHub account works).

### 2.2 Select the Python interpreter

This is the step most likely to go wrong this week — make sure you do it in class.

1. Open an empty folder (or the sample project folder distributed by the instructor).
2. Press `Ctrl+Shift+P` (Mac: `Cmd+Shift+P`), type and select **Python: Select Interpreter**.
3. Select the 3.13 you installed in step 1; the path should contain `Python313` (e.g. `C:\Users\<your-username>\AppData\Local\Programs\Python\Python313\python.exe`).
   - Do **not** select `anaconda3`
   - Do **not** select the Store alias under WindowsApps
4. Close the old terminal, open a new one, and run `python --version` again — you should see `3.13.x`.

> Take only the command-palette route (`Ctrl+Shift+P`). Do not edit the system PATH or settings.json — it is easy to pick the wrong interpreter that way.

### 2.3 Install the packages this week needs

There is no personal project repository yet this week, so install the packages needed by this week's cases into the current Python first:

```text
python -m pip install pandas jieba
```

- **pandas**: the foundational data-analysis library; case data loads into pandas DataFrames
- **jieba**: a Chinese word-segmentation library; a dependency of the case-nlp Guba stock-forum text analysis case

After installing, have Cursor generate a verification script: read `weeks/week01/case-nlp/cleaned_300251_comments.csv`, count how many comments contain "韭菜" (the "leek"/sucker keyword), print the result, and **click Run with no errors in the terminal**.

Set up the personal project's `.venv` virtual environment later, in Part 3, when you build the repository.

---

## Part 3: Install opencode

[opencode](https://opencode.ai/) is a command-line AI coding assistant. Starting in W1, this course uses it to take over personal projects (reading `AGENTS.md`, generating code in conversation, editing files directly and running them). It is built on Node.js, so install Node first, then install `opencode-ai` globally (the name must include `-ai`; do not install `opencode`).

### 3.1 Install Node.js

1. Open [https://nodejs.org](https://nodejs.org)
2. Download **LTS** (currently **24.x**, e.g. 24.21.0). **Do not click Current** (currently 26.x).
3. After installing, **close the old terminal and open a new one** — PowerShell (or Mac Terminal) — and type:

```text
node -v
npm -v
```

You should see `v24.x.x` and a line showing the npm version. `npm` is Node's package manager.

**Common Windows PowerShell trap**: if you see "npm.ps1 cannot be loaded because running scripts is disabled on this system" — **Node is already installed** (as long as `npm.cmd -v` prints a version). Fix it either way:

```text
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Type `Y`, close and reopen the terminal, then try `npm -v` again. No admin rights needed. Alternatively, leave the policy alone and always use `npm.cmd` from now on (e.g. `npm.cmd install -g opencode-ai`).

If you already have Node 18 / 20 and `npm -v` works: try step 3.2 first; only install LTS 24 if installing `opencode-ai` fails.

### 3.2 Install opencode

Once Node passes the acceptance check, run in the same terminal:

```text
npm install -g opencode-ai
```

If PowerShell still blocks scripts, use:

```text
npm.cmd install -g opencode-ai
```

Verify:

```text
opencode --version
opencode --help
```

This step only passes if it prints a version number and the help shows usage. Take a screenshot of the `--version` line for your environment record.

### 3.3 Opening opencode for the first time

**You must open it in the project root** (the folder containing `AGENTS.md`), not in some other folder. This week, first create a practice project folder:

```text
mkdir ai4s-my-project
cd ai4s-my-project
```

Inside this folder, type:

```text
opencode
```

A terminal interface (TUI) opens. On first launch you need to choose a model / sign in:

- **The default free model is enough to follow the course**
- If you have a paid model or token plan, you may connect it yourself

### 3.4 Try a few commands once it is installed

With the interface open, type `/` in the input box, then try these:

| Command | What it does |
|---|---|
| `/connect` | Connect a model provider (sign in or enter an API key / token plan). You can skip this with the default free model |
| `/model` | View and switch models (the default free model is enough to follow the course) |
| `/session` | View and switch conversations; use it to change topics within one class without exiting |
| `/compact` | Compress the current conversation to free up context. Use it when things slow down after a long chat or when it warns the context is too long |

### 3.5 opencode's working mode: chat → edit files → run

opencode is not just a chat tool — it can **edit files directly and run scripts**. This is the key working mode for research programming and the core difference from web-based Chat. The two exercises below correspond to in-class group labs (same task, different questions / having the AI modify a script): follow along in class, then review on your own afterwards.

**Exercise 1 · Same task, different questions (corresponds to in-class lab 1)**: the same task, two ways of asking — see how much the outputs differ.

> Prepare the data first: copy `cleaned_300251_comments.csv` (~46 MB) into your `ai4s-my-project` folder — from the course repository `weeks/week01/case-nlp/`, or download it from the course group. The paths in the prompts below assume this.

First try a vague prompt — type into the opencode input box:

```text
Help me analyze these stock-forum comments
```

See what it produces (usually some generic textual advice, or a question back asking where your data is).

Now try a precise prompt — state the data clearly and list every requirement:

```text
I am a social-science PhD student who just installed Python and pandas.
cleaned_300251_comments.csv in the current directory contains about 124,000
comments from the Guba stock forum of Enlight Media (300251), with two columns:
date and comment.

Requirements:
1. Write a script mini_emotion.py in the current directory that counts how many
   comments contain each of the keywords "韭菜" (leek/sucker), "利好" (good news),
   "崩盘" (crash), and "涨停" (limit-up)
2. For each keyword, also find the year with the most comments (group by year of date)
3. Print the results
4. Read with pandas; do not call any external API
5. It must run in a Windows terminal: python mini_emotion.py
```

Compare the outputs of the two prompts: **state clearly what you want, give enough context, and give enough constraints** — ask well, and the AI gets it right.

opencode will generate the file and, after your confirmation, write it straight to disk. **Click Run**; this step only passes if the terminal shows no errors.

**Exercise 2 · Have the AI modify the script (corresponds to in-class lab 2)**: next, have opencode modify the script to score sentiment with a lexicon and output a daily sentiment score.

> Prepare the data too: also copy `zhang_unformal_pos.txt` (positive word list) and `zhang_unformal_neg.txt` (negative word list) into your `ai4s-my-project` folder (alongside the CSV; all in the course repository `weeks/week01/case-nlp/`). This is an online stock-forum sentiment lexicon, one word per line — the same one used by the lexicon method in Part 3 of the in-class app.py and by the after-class notebook.

```text
Please modify mini_emotion.py: in addition to the keyword counts, add lexicon-based
daily sentiment scores —
the current directory has zhang_unformal_pos.txt (positive word list) and
zhang_unformal_neg.txt (negative word list), one word per line.

Requirements:
1. Read both lexicons, dropping empty lines and leading/trailing whitespace
2. Segment each comment with jieba; a word hitting the positive list scores +1,
   a word hitting the negative list scores −1 (repeated occurrences count repeatedly)
3. Aggregate each comment's score by date to get a daily sentiment score
4. Print the 5 highest-scoring and 5 lowest-scoring days, and save the daily
   scores to daily_sentiment.csv
5. Keep the original keyword-count functionality; do not delete it
6. It must run in a Windows terminal: python mini_emotion.py
```

Segmenting and scoring 124,000 comments takes about 1–2 minutes (possibly longer on student machines) — a normal wait, and a good moment to feel that "text data has to be computed".

After the modification, **click Run again** and watch the terminal output — this is the full "chat → edit files → run" loop: the AI edits files on disk directly, and you can run them right away. The daily sentiment scores produced here use the same lexicon logic as the "daily sentiment curve" in Part 5 of Section 1's app.py — you have now run the lexicon method with your own hands. Once it works, you can keep iterating: add your own words to the lexicon and see how the scores change. Reference/fallback script: `case-nlp/daily_sentiment.py`.

### 3.6 AGENTS.md: making opencode understand your project

Create an `AGENTS.md` in the project root and write clearly:

- The project goal (one sentence)
- The tech stack (Python 3.13, pandas, jieba, etc.)
- Directory structure conventions
- Code style preferences

opencode reads this file automatically on startup and uses it as context for all later conversations. This is what sets opencode apart from an ordinary Chat tool — it "remembers" your project. See the [opencode docs: AGENTS.md and `/init`](https://opencode.ai/docs/zh-cn/rules/#%E5%88%9D%E5%A7%8B%E5%8C%96) for details.

This week, just write a minimal `AGENTS.md` (3–5 lines is fine) and refine it gradually as the project evolves.

---

## Installation order quick reference

| Step | Acceptance command | Screenshot for the record |
|---|---|---|
| 1. Python 3.13 | `python --version` → 3.13.x | ✅ |
| 2. Cursor + select interpreter | `Ctrl+Shift+P → Python: Select Interpreter`, pick Python313 | ✅ |
| 3. Install pandas + jieba | `python -m pip install pandas jieba` with no errors | — |
| 4. Node.js LTS | `node -v` → v24.x | — |
| 5. opencode | `opencode --version` | ✅ |
| 6. First script runs | `python mini_emotion.py` with no terminal errors | ✅ |

---

## If you get stuck

- **Downloads won't complete**: switch to the campus network / a phone hotspot; or use the offline installers the instructor shared in the course group.
- **`python` is not 3.13**: add the install directory to PATH, or reinstall with "Add to PATH" checked; if Anaconda is installed, run `conda config --set auto_activate_base false` and reopen the terminal.
- **Cursor's Run button is greyed out / says No interpreter**: `Ctrl+Shift+P → Python: Select Interpreter` and pick `Python313`.
- **PowerShell blocks npm**: use `npm.cmd` instead of `npm`, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` and reopen the terminal.
- **opencode won't install**: first confirm `node -v` works; if it still fails, post a screenshot of the error in the course group and make it up over the weekend.
- **Can't connect to a model**: use the default free model first; if you have an API key, follow the `/connect` instructions to connect it.
- **Can't set up the environment on your computer**: borrow a classmate's machine for the in-class demo and post an error screenshot in the course group; a failed install does not zero out this week's deliverable, but you must catch up within the week.

---

## Reference resources

- [opencode official site](https://opencode.ai/) / [opencode docs](https://opencode.ai/docs/) / [AGENTS.md rules](https://opencode.ai/docs/zh-cn/rules/)
- [Cursor official site](https://cursor.com/cn) / [Cursor docs](https://docs.cursor.com/)
- [Python official site](https://www.python.org/downloads/)
- [Node.js official site](https://nodejs.org/)
- Materials with the same name from the undergraduate course (with more troubleshooting details, for reference): `data-analysis/weeks/week01/python-setup.md`, `data-analysis/weeks/week02/opencode-setup.md`