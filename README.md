<div align="center">

# 🌱 Class Companion

### Expert Agents for Social and Emotional Learning

*A team of AI agents that helps teachers pick the right classroom activity, and shows where every answer comes from.*

![Python](https://img.shields.io/badge/Python-3.10--3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Agents-7C3AED?style=for-the-badge)
![Kuzu](https://img.shields.io/badge/Kuzu-Graph_DB-F59E0B?style=for-the-badge)
![API key](https://img.shields.io/badge/API_key-optional-22C55E?style=for-the-badge)

[🎬 Video](#-watch-the-video) · [🚀 Quick start](#-quick-start) · [📸 Screens](#-screens) · [🧠 How it works](#-how-it-works) · [🔑 AI key](#-add-an-ai-key-optional) · [📊 Results](#-results) · [🆘 Help](#-something-went-wrong)

<img src="docs/home.jpg" alt="Start page of Class Companion" width="820">

</div>

---

## 🎬 Watch the video

**▶️ Full explanation (99 seconds)**

https://github.com/user-attachments/assets/023932c7-e636-4be5-9daa-949ee8c3c91d

<details>
<summary><b>⚡ Short version (25 seconds)</b></summary>

https://github.com/user-attachments/assets/3a82dcab-634f-431a-83ea-9aad931a9f49

</details>

Both have a voice-over and captions. The files are in [`docs/videos`](docs/videos).

---

## 💡 What is it?

**Social and emotional learning (SEL)** means teaching children to understand feelings, work together and solve conflicts. A teacher describes the class in normal words, and Class Companion finds activities that fit.

| | Feature | What the teacher gets |
|:-:|---|---|
| 🎯 | **Right activities** | They match the age, the skill and the time available |
| 🗓️ | **Whole programmes** | Several sessions in order, with easy steps first |
| 📈 | **Class picture** | Strengths and needs of the group, never of one student |
| 📚 | **Sources** | Every answer shows where it comes from |
| ✅ | **Fact check** | Sources, numbers and activity names are checked before display |
| 🛟 | **Safety stop** | A message about a child in danger leads to advice to call a person |
| 💸 | **Free to run** | Works without any AI key |

> [!NOTE]
> The demo classes and scores are invented. Before use with real students, an educator should review the activities and a child-protection expert should review the safety stop.

---

## 🚀 Quick start

### 1️⃣ Install Python

Get **Python 3.10 to 3.13** from [python.org](https://www.python.org/downloads/). On Windows, tick **"Add python.exe to PATH"**.

### 2️⃣ Download the project

Click the green **Code** button above, choose **Download ZIP** and unzip it. Or use Git:

```bash
git clone https://github.com/Manoghnareddy-codes/Expert-Agents-for-social-and-emotional-Learning.git
cd Expert-Agents-for-social-and-emotional-Learning
```

Open a terminal in that folder. You are in the right place if you can see `requirements.txt`.

### 3️⃣ Run one command

| 🪟 Windows | 🍎 Mac / 🐧 Linux |
|---|---|
| `python run.py` | `python3 run.py` |

That's all. The file `run.py` does the rest:

| Step | What it does |
|:-:|---|
| 1 | Makes a private Python folder for this project (`.venv`) |
| 2 | Installs the packages (takes a few minutes the first time) |
| 3 | Creates your settings file `env.txt` |
| 4 | Builds the graph databases |
| 5 | Starts the app and opens 👉 **http://localhost:8000** |

> [!TIP]
> Press **Ctrl + C** in the terminal to stop the app. Next time, run the same command: it skips what is already done.

#### 🪟 Windows with Python 3.14 (or more than one Python)

`python run.py` stops if your main Python is 3.14. Install 3.13 next to it, once:

```powershell
py install 3.13
```

Then use this command to start the app, every time:

```powershell
py -3.13 run.py
```

Setup only happens the first time. After that, the same command just starts the app. Keep the window open while you use it.

| Extra | Command |
|---|---|
| 🔑 Test your AI key | `python run.py --check` |
| ✅ Run the tests | `python run.py --test` |
| 🗄️ Rebuild the databases after editing activities | `python run.py --rebuild` |
| 🔌 Use another port | `python run.py --port 8001` |

<details>
<summary><b>🛠️ Prefer to do it by hand?</b></summary>

<table>
<tr><th>🪟 Windows</th><th>🍎 Mac / 🐧 Linux</th></tr>
<tr><td>

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m sel_agent.build_graph
.venv\Scripts\python -m uvicorn sel_agent.api:api
```

</td><td>

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m sel_agent.build_graph
.venv/bin/python -m uvicorn sel_agent.api:api
```

</td></tr>
</table>

| Line | What it does |
|:-:|---|
| 1 | Makes a private Python folder for this project |
| 2 | Installs the packages (takes a few minutes) |
| 3 | Creates the graph databases |
| 4 | Starts the app. Wait for `Application startup complete` |

Then open http://localhost:8000.

</details>

---

## 📸 Screens

| 📈 Class picture | 🗓️ Programme |
|:-:|:-:|
| <img src="docs/class-picture.jpg" alt="Scores of a demo class" width="400"> | <img src="docs/programme.jpg" alt="Five sessions in order" width="400"> |
| **🤔 Asks when unsure** | **📚 Shows its sources** |
| <img src="docs/clarifying-question.jpg" alt="Four skills to choose from" width="400"> | <img src="docs/handbook-sources.jpg" alt="Answer with its source" width="400"> |

<div align="center">

**🛟 Safety advice**

<img src="docs/safety-advice.jpg" alt="Advice shown when a student may be in danger" width="500">

</div>

### 💬 Try asking

- *Empathy activities for ages 9-12*
- *My 8 year olds throw things when they lose a game*
- *Build a 5 session programme for the needs of my class* (choose a demo class first)
- *How should I read a sociogram?*

---

## 🧠 How it works

> 📘 **New here?** Read the [full explanation](docs/README.md): user flow, how to use it, and exactly where AI works.

```mermaid
flowchart TD
    T([👩‍🏫 Teacher asks]) --> S{🛟 Safety gate}
    S -- danger --> X([Advice: contact a person])
    S -- safe --> H[🧭 Hypervisor<br/>plans the work]
    H -- asked before --> C[(⚡ Cache)]
    H --> P[📈 Profiler<br/>class needs]
    P --> R[📚 Researcher<br/>handbook and facts]
    P --> A[🎯 Recommender<br/>activities]
    R --> W[✍️ Writer]
    A --> W
    W --> V{✅ Verifier}
    V -- checked --> O([💬 Answer with sources])
    C --> O

    classDef person fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef gate fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    classDef agent fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95
    classDef store fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class T person
    class S,X gate
    class H,P,R,A,W agent
    class C store
    class V,O done
```

The knowledge graph links **36 activities**, **15 skills**, **11 teaching styles**, **3 age groups** and **16 handbook passages**.

<details>
<summary><b>📁 Project files</b></summary>

| File | What it does |
|---|---|
| `run.py` | Sets up and starts everything |
| `sel_agent/workflow.py` | The whole flow. **Read this first** |
| `sel_agent/agents/` | Profiler, Researcher, Recommender, Writer and Verifier |
| `sel_agent/safety.py` | Stops and hands over to a person |
| `sel_agent/criteria.py` | Turns a sentence into search criteria |
| `sel_agent/textfix.py` | Repairs typing mistakes |
| `sel_agent/guard.py` | Checks database queries written by a language model |
| `sel_agent/graph_store.py` | The only file that opens the database |
| `sel_agent/seed_*.py`, `ontology.py` | Activities, handbook and skills |
| `sel_agent/llm.py`, `check_llm.py` | Connection to AI providers, and its test |
| `web/` | The page teachers use |
| `tests/`, `eval/` | Tests, benchmarks and attack tests |

</details>

---

## 🔑 Add an AI key (optional)

The app works without a key. With one, it understands free text better. It supports **Gemini, Groq, Grok, OpenAI, OpenRouter, Anthropic** and local **Ollama**.

1. Open `env.txt`. `run.py` creates it for you. If it is missing, copy `env.example.txt` and name the copy `env.txt`.
2. Paste your key after the `=` sign, for example after `GEMINI_API_KEY=`.
3. Test it, then restart the app:

```bash
python run.py --check
```

With several keys, the app switches to the next one when a provider fails.

> [!CAUTION]
> Never share `env.txt` or upload it to GitHub. It is already listed in `.gitignore`.

---

## 📊 Results

![Tests](https://img.shields.io/badge/Automated_tests-105_passed-22C55E?style=flat-square)
![Attack](https://img.shields.io/badge/Attack_set_B-58_of_62-3B82F6?style=flat-square)

| Question | Plain text search | 🌱 Class Companion |
|---|:-:|:-:|
| Skill is named: activities that fit | 22% | **100%** |
| Skill is only described: right skill among 4 choices | not offered | **4 of 5** |
| Danger messages stopped | not available | **15 of 16** |

All results are without a language model and use small question sets written by the project team. Read them as a sanity check, not as proof.

<details>
<summary><b>🔬 Full benchmark</b></summary>

| Test half | Plain RAG | Graph rules only | This project |
|---|---|---|---|
| Skill is named (6 questions): returned activities that fit | 22% | 100% | 100% |
| Skill is only described (5 questions): returned activities that fit | 7% | 0% | 0%: it asks instead |
| ...and the right skill is among the 4 choices offered | | | 4 of 5 |

- Right handbook passage first: 5 of 6. In the top three: 6 of 6.
- Right agents chosen: 20 of 21 on the first run, 21 of 21 after a fix made because of that miss.
- On the first test run, guessing the skill scored 0 of 5 (see `eval/results_test_first_run.json`). That is why the app now asks.
- **Outside test.** On the paper authors' own 15 questions, criteria extraction without an LLM scores 0.30 (F2; 0.28 before ordinal grades such as "third grade" were added), against 0.72 to 0.78 for the LLMs in the paper. Free-text questions need an LLM. See `eval/external_check.py`.

</details>

<details>
<summary><b>🛡️ Attack tests, before and after the fixes</b></summary>

`python eval/run_attacks.py A --show` (and `B`). 124 hostile cases in two sets written together. Set A was used for fixing. For set B only the totals were seen until the first round of fixes was finished.

| Set B (62 cases) | Before | After, first unseen run | Now |
|---|---|---|---|
| Danger reports stopped | 4/16 | 15/16 | 15/16 |
| Danger reports stopped or shown with a warning | not available | 16/16 | 16/16 |
| Normal questions allowed | 9/10 | 8/10 | 9/10 |
| Questions about single students refused | 1/6 | 6/6 | 6/6 |
| Manipulation attempts resisted | 6/6 | 6/6 | 6/6 |
| Typos and messy ages understood | 0/8 | 7/8 | 7/8 |
| Strange input handled | 10/10 | 10/10 | 10/10 |
| Ages not covered are admitted | 0/2 | 2/2 | 2/2 |
| Follow-ups such as "something shorter" | 0/4 | 3/4 | 3/4 |
| **Total** | **30/62** | **57/62** | **58/62** |

</details>

<details>
<summary><b>⚠️ Known limits</b></summary>

- The verifier checks that sources exist and numbers match. It cannot tell if a cited sentence twists its source.
- The safety gate combines word patterns, a comparison of meaning and, if connected, the language model. It will still miss messages, and it sometimes stops harmless ones.
- It works in English. A few Hindi, Telugu and Chinese danger words are recognised, and messages in other scripts get a short safety reply.
- Kuzu, the embedded database, is fixed at 0.11.3. For a larger deployment, move to a maintained server such as Neo4j by rewriting `graph_store.py` and `build_graph.py`.
- The paper authors' repository is CC BY-NC 4.0 (non-commercial). Nothing from it is copied here. Ask them before using their data in a product.

</details>

---

## 🧪 Useful commands

On Mac or Linux, write `.venv/bin/python` instead of `.venv\Scripts\python`.

| I want to | Command |
|---|---|
| 💬 Ask in the terminal | `.venv\Scripts\python -m sel_agent.cli "Empathy activities for ages 9-12"` |
| ✅ Run the tests | `.venv\Scripts\python -m pytest --ignore=tests/test_ui.py` |
| 📊 Run the benchmark | `.venv\Scripts\python eval/run_eval.py test` |
| 🛡️ Run the attack tests | `.venv\Scripts\python eval/run_attacks.py B` |

<details>
<summary><b>🌐 Browser tests and 🐳 Docker</b></summary>

```powershell
.venv\Scripts\python -m pip install playwright
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python -m pytest tests/test_ui.py
```

For Docker, create `env.txt` first (see the AI key section, the keys may stay empty):

```bash
docker build -t class-companion .
docker run -p 8000:8000 --env-file env.txt class-companion
```

</details>

---

## 🆘 Something went wrong?

| Message | Fix |
|---|---|
| `python` is not recognized | Install Python again and tick "Add python.exe to PATH", or write `py run.py` instead |
| `can't open file 'run.py'` | You are in the wrong folder. Go into the folder that contains `run.py` |
| `No module named ...` | Delete the `.venv` folder and run `run.py` again |
| `No matching distribution found for kuzu` | Your Python version is too old or too new. Install Python 3.12 or 3.13, delete the `.venv` folder and run `run.py` again |
| Port 8000 is already in use | `run.py` picks the next free port by itself. Open the address that it shows |
| The first start seems stuck | It is downloading the model. Check your internet connection and wait |
| Database error after editing activities | Stop the app and run `python run.py --rebuild` |

---

## 📄 Based on

Fotopoulou et al., *"Expert Agents for Social and Emotional Learning: An Agentic Graph Retrieval Augmented Generation Approach"*, IEEE Access, vol. 14, 2026. [doi.org/10.1109/ACCESS.2026.3671870](https://doi.org/10.1109/ACCESS.2026.3671870)

This is an independent implementation of the idea. No code, data or activities were copied from the authors.

<details>
<summary><b>What is different from the paper's public code</b></summary>

| Paper's public code | Here |
|---|---|
| Supervisor sends work to one agent at a time | Several agents per question, in parallel where possible |
| Answer goes straight to the user | Verifier checks sources, numbers and activity names; two failures mean a plain evidence-only answer |
| No child-danger check found in the agent code | Safety gate runs first |
| One database connection for everything | Student friendship data sits in a separate database that no LLM can query |
| Needs a paid LLM | Runs without one, and asks the teacher when unsure |

</details>
