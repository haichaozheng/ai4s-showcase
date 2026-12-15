# W2 Personal Project Virtual Environment

> Audience: AI4S course, Week 2, social-science PhD students. In W1 you got the in-class script (`mini_emotion.py`) running on the system Python; now we consolidate the environment into a project-local `.venv`, and all research scripts for the following 9 weeks run from here.  
> Prerequisites: you have installed **Python 3.13** + Cursor + opencode following `weeks/week01/setup.md`; opencode opens in the **project root**.  
> Course convention: use `python -m venv .venv`; do not use Anaconda / conda as the project environment.

The Python installed system-wide in W1 only guarantees "there is an interpreter on this computer". Starting in W2 you begin building your personal AI4S toolkit — literature retrieval scripts, RAG knowledge bases, and empirical-analysis code all run inside the project. These packages go into the repository's `.venv`; from now on, switching machines, a classmate reproducing your work, and your final toolkit-repo submission all rely on `requirements.txt`. Stop piling packages into the system Python.

**You must open opencode in the project root** (the folder containing `AGENTS.md`). Do not create `.venv` in any other folder.

---

## 1. First ask: what is a virtual environment, and what are the options

Hand the whole paragraph below to opencode (ask it as a beginner):

> I'm a complete beginner at Python projects. Tell me what virtual environments are for, and what methods exist for creating one for my project?

Just listen to the answer. It may mention conda, poetry, uv, `virtualenv`, and so on. **This course uses exactly one**: the `venv` built into Python, with the directory always named `.venv`. Do not use Anaconda; do not name the environment `.env` (that's where API keys go, and you'll use it from W2 on).

Why `.venv` in this course: Cursor looks for that name; common `.gitignore` templates already list `.venv/`. Don't rename it for class or homework.

---



## 2. Have opencode create the environment per the course convention

Continue asking (same conversation turn is fine):

> Please use Python's built-in venv to create a virtual environment named `.venv` in the current project root. I'm on Python 3.13. Don't use conda. Once it's created, tell me how to activate it on Windows and Mac respectively, and how to add `.venv/` to `.gitignore`.

You can also run this yourself in a root-directory terminal:

```text
python -m venv .venv
```

Meaning: `python` is the interpreter; `-m` means "run a built-in tool" (not a file in the current folder); `venv` creates the environment; `.venv` is the new directory. Once created, packages install only into this project — your system and Anaconda stay clean.

If `python --version` is not 3.13 (common when Anaconda is installed), use:

```text
py -3.13 -m venv .venv
```

On Mac, it's usually `python3 -m venv .venv`.

---



## 3. Activation (for installing packages in the terminal; not needed every time you open the project)

Windows (PowerShell):

```text
.\.venv\Scripts\activate
```

Meaning: `.` is the current folder → `.venv` is the environment directory just created → `Scripts` holds the Windows launcher scripts → `activate` enables this environment. Once active, `python` / `pip` in this window point to `.venv`. A `(.venv)` prefix in the prompt means success.

If it says scripts can't run: run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` first, then retry activation.

Mac / Linux:

```text
source .venv/bin/activate
```

After activating, run `python --version` again — it should still be 3.13.

---



## 4. Install this course's starter packages

Install in a terminal where `(.venv)` **already appears**. W1's text scripts need `pandas` + `jieba`; W2's literature retrieval needs `requests` (calling the Semantic Scholar / Crossref APIs); W3's RAG knowledge base needs `chromadb` + `sentence-transformers` (embedding models; the first run automatically downloads a model file of about 90 MB). You can also ask opencode:

> The environment is already activated. Please install pandas, jieba, requests, chromadb, and sentence-transformers for me, and generate a `requirements.txt`. Do not commit the `.venv` folder.

If a `requirements.txt` already exists:

```text
python -m pip install -r requirements.txt
```

If the file doesn't exist yet:

```text
python -m pip install pandas requests chromadb sentence-transformers
python -m pip freeze > requirements.txt
```

`pip freeze` writes the packages and versions currently installed in the environment into the file. Both PowerShell and CMD support `>`.

From W4 on, add packages as your research requires: `openai` for calling LLM APIs; `statsmodels` / `linearmodels` for econometric empirical analysis; `scikit-learn` / `jieba` for text analysis. After each addition, re-run `python -m pip freeze > requirements.txt`.

---



## 5. Select the interpreter in Cursor (daily use; pick it once and it's remembered)

After creating `.venv`, **do not assume it activates automatically.** For everyday project work in Cursor, use:

`Ctrl+Shift+P` → **Python: Select Interpreter** → select the project's `.venv` (the path should contain `.venv`)

This mainly controls **which Python is used when you click "Run"**; pick it once and it's remembered. Don't select Anaconda's `base` again, and don't pick the system `Python313` as this project's everyday interpreter.

It's normal for the terminal not to show `(.venv)`: clicking Run still uses the interpreter you selected. Only when you want to type `python` / `pip` yourself in the terminal do you repeat Step 3.

---



## If you get stuck

- No `(.venv)` in the terminal: normal. Everyday "Run" relies on the interpreter selected in Step 5; activate only when typing `python` / `pip` in the terminal.
- `python -m venv` errors out, or the result isn't 3.13: confirm `py -3.13 --version`, then use `py -3.13 -m venv .venv`.
- Still Anaconda / 3.9 after activating: run `conda config --set auto_activate_base false`, close all terminals and reopen; re-select the `.venv` interpreter in Cursor.
- opencode suggests conda / poetry: thank it, but stick with `python -m venv .venv` as this page says.
- `sentence-transformers` model download is slow / times out: set the environment variable `set HF_ENDPOINT=https://hf-mirror.com` and retry (details in W3 `RAG-lab.md`).
- Package installation is very slow or fails: switch to the campus network / a phone hotspot; or use the Tsinghua mirror `pip install <package> -i https://pypi.tuna.tsinghua.edu.cn/simple`.
- A classmate clones your repo and can't run it: check whether `requirements.txt` was committed, and whether `.venv/` was accidentally committed. They should run Steps 2–5 of this page locally on their own machine.