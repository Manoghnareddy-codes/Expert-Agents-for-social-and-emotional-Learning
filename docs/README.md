<div align="center">

# 🌱 Class Companion, explained

**What it does, how to use it, and exactly where AI works**

![Read time](https://img.shields.io/badge/Read_time-8_minutes-2563EB?style=for-the-badge)
![Level](https://img.shields.io/badge/Level-beginner-16A34A?style=for-the-badge)
![AI key](https://img.shields.io/badge/AI_key-optional-F59E0B?style=for-the-badge)

[What it is](#-what-it-is) &nbsp;|&nbsp; [User flow](#-user-flow) &nbsp;|&nbsp; [How to use it](#-how-to-use-it) &nbsp;|&nbsp; [Where AI works](#-where-ai-works) &nbsp;|&nbsp; [Inside the app](#-inside-the-app) &nbsp;|&nbsp; [Words to know](#-words-to-know)

<img src="home.jpg" alt="The first page of Class Companion" width="720">

</div>

---

## 💡 What it is

A teacher writes what is happening in class, in normal words:

> *My 8 year olds throw things and scream when they lose a game.*

Class Companion finds a classroom activity that fits, gives the steps, and shows where the answer came from. The topic is **SEL, social and emotional learning**: skills such as calming down, teamwork and empathy.

| 😟 The problem | ✅ What Class Companion does |
|---|---|
| Handbooks take long to search | Finds activities in seconds |
| A normal chatbot can invent facts | Uses only its own library, and checks every source and number |
| A chatbot guesses when a request is unclear | Asks one question |
| A child may be in danger | Stops, and tells the teacher to contact a person |

---

## 👣 User flow

What the teacher sees, from the first click to the finished plan.

```mermaid
flowchart TD
    A([👩‍🏫 Open the page]) --> B[Choose a class<br/>optional]
    B --> C[Describe the class or ask a question]
    C --> D{Could a child<br/>be in danger?}
    D -- yes --> E([🛟 Safety advice:<br/>contact a person])
    D -- no --> F{Is the skill clear?}
    F -- no --> G[🤔 Pick one of four skills]
    G --> H
    F -- yes --> H[🎯 Activities with time, age and steps]
    H --> I{Is it right?}
    I -- change it --> J[Shorter, different ones,<br/>another age, or a programme]
    J --> H
    I -- yes --> K[➕ Add to plan]
    K --> L([🖨️ Print or copy the plan])

    classDef person fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef danger fill:#FEE2E2,stroke:#DC2626,color:#7F1D1D
    classDef step fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95
    classDef ask fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class A,B,C person
    class D,E danger
    class F,G,I,J ask
    class H,K step
    class L done
```

---

## 🚀 How to use it

### 1. Start the app

You need Python 3.10 to 3.13. Open a terminal in the project folder and run one command.

| 🪟 Windows | 🍎 Mac and 🐧 Linux |
|---|---|
| `python run.py` | `python3 run.py` |

It installs everything, builds the databases and opens the page. The first start takes a few minutes. To stop it, press `Ctrl + C` in the terminal.

### 2. Ask

| I want | Write something like |
|---|---|
| 🎯 Activities for a skill | *Empathy activities for ages 9-12* |
| 😤 Help with a situation | *My 8 year olds throw things when they lose a game* |
| 📈 A picture of my class | Choose a demo class, then ask *How is my class doing?* |
| 🗓️ Several sessions in order | Choose a demo class, then ask *Build a 5 session programme for the needs of my class* |
| 📚 An explanation | *How should I read a sociogram?* |

### 3. Answer its question, if it asks one

When you describe a situation without naming a skill, the app may not be sure. It then shows four skills. Pick the closest one.

<p align="center"><img src="clarifying-question.jpg" alt="The app offers four skills to choose from" width="620"></p>

### 4. Change the result

Click **Shorter**, **Different ones**, an age group, or **Make it a programme**. It remembers what you asked before.

<p align="center"><img src="programme.jpg" alt="A programme of five sessions with the easy steps first" width="620"></p>

### 5. Keep it

Click **Show steps** to read an activity and **Add to plan** to keep it. Open **My plan** to print or copy your list.

### 6. Check where it came from

Open **Where this comes from** under any answer. It shows the sources and what each agent did.

<p align="center"><img src="handbook-sources.jpg" alt="An answer with its source and the steps of each agent" width="620"></p>

---

## 🤖 Where AI works

There are **two kinds of AI** in this project, and some parts use **no AI on purpose**.

| | 🧲 Meaning search | 💬 Language model |
|---|---|---|
| **What it is** | A small AI model that turns text into numbers, so texts with similar meaning sit close together | A large AI model that reads and writes text, such as Gemini, Groq or Grok |
| **Where it runs** | On your computer | At the AI company, through the internet |
| **Needs a key** | No | Yes, in `env.txt` |
| **When it is on** | Always | Only after you add a key |

### Step by step

| Step | 🧲 Meaning search | 💬 Language model (with a key) | 🔒 Fixed rules, no AI |
|---|---|---|---|
| 🛟 **Safety gate** | Compares the message with examples of danger | Gives a second opinion: danger or safe | Looks for danger words and phrases |
| 🧭 **Hypervisor** | | | Reads skill, age and time, then picks the agents |
| ⚡ **Cache** | Finds nearly the same earlier question | | Skill, age and class must match exactly |
| 📈 **Profiler** | | | Reads the scores of the class, never of one child |
| 📚 **Researcher** | Finds the best handbook passages | Writes a database query for unusual counting questions | Checks that query before it may run |
| 🎯 **Recommender** | Ranks activities, and finds the four skills to offer | Works out the skill, style or age when they were not given | Age and skill must fit |
| ✍️ **Writer** | | Writes the answer in warmer words | Without a key, builds the answer from a template |
| ✅ **Verifier** | | | Checks sources, numbers and activity names |

> [!IMPORTANT]
> The language model never has the last word. Its text goes through the Verifier. If it fails twice, it is thrown away and the template answer is shown.

### With and without a key

```mermaid
flowchart TD
    Q([Teacher's words]) --> K{Is there<br/>an AI key?}
    K -- no --> N1[Rules and<br/>meaning search] --> N2[Template answer]
    K -- yes --> Y1[Rules, meaning search<br/>and language model] --> Y2[Answer written<br/>by the model]
    Y2 --> V{✅ Verifier}
    V -- correct --> O([💬 Answer with sources])
    V -- wrong twice --> N2
    N2 --> O

    classDef person fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef local fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef ai fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class Q person
    class K,N1,N2 local
    class Y1,Y2 ai
    class V,O done
```

### What is sent to the AI company

| Situation | What leaves your computer |
|---|---|
| No key | No question and no class data |
| With a key | The teacher's message, and the facts used for the answer. If a class is chosen, that includes the class summary |
| Message already stopped by the rules or the meaning search | Nothing |

> [!CAUTION]
> With a key, the message itself is sent. Do not write the real names of children.

### Turn the language model on

1. Open `env.txt` and paste your key after the `=` sign, for example `GROQ_API_KEY=`.
2. Test it with `python run.py --check`.
3. Start the app again.

Never upload `env.txt` or paste a key into a chat.

---

## 🧠 Inside the app

### The team of agents

An **agent** is a part of the program with one job. Here they work like a small office.

| Agent | Its job, in one line | File |
|---|---|---|
| 🛟 Safety gate | Is a child in danger? If so, stop | `sel_agent/safety.py` |
| 🧭 Hypervisor | The manager: what is asked, and who does it? | `sel_agent/criteria.py` |
| 📈 Profiler | What does this class need? | `sel_agent/agents/profiler.py` |
| 📚 Researcher | What does the handbook say? | `sel_agent/agents/researcher.py` |
| 🎯 Recommender | Which activities fit? | `sel_agent/agents/recommender.py` |
| ✍️ Writer and ✅ Verifier | Write the answer, then check it | `sel_agent/agents/writer.py` |

The whole flow is in [`sel_agent/workflow.py`](../sel_agent/workflow.py). Read that file first.

### One question from start to end

```mermaid
sequenceDiagram
    actor T as 👩‍🏫 Teacher
    participant S as 🛟 Safety gate
    participant H as 🧭 Hypervisor
    participant R as 🎯 Recommender
    participant G as 🗺️ Knowledge graph
    participant W as ✍️ Writer and ✅ Verifier

    T->>S: My 8 year olds scream when they lose
    S->>H: No danger found
    H->>R: Find activities for ages 6-8
    R-->>T: Which skill is closest?
    T->>S: Emotional regulation
    S->>H: No danger found
    H->>R: Skill and age are clear now
    R->>G: Which activities fit both?
    G-->>R: Balloon Breathing, The Volcano Plan, ...
    R->>W: Activities with their facts
    W-->>T: Checked answer with steps and sources
```

This is the path without a key. With a key, the language model may work out the skill itself, and then no question is needed.

### The knowledge graph

A **knowledge graph** is a map of facts: dots joined by lines. A normal search looks for similar words. The map knows which activity teaches which skill, and for which age.

```mermaid
flowchart LR
    A[🎈 Balloon Breathing<br/>10 minutes] -- develops --> C((Emotional<br/>regulation))
    B[🌋 The Volcano Plan<br/>25 minutes] -- develops --> C
    A -- suits --> D[Ages 6-8]
    B -- suits --> D
    H[📖 Handbook passage] -- is about --> C

    classDef act fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef skill fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef other fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95
    class A,B act
    class C skill
    class D,H other
```

| 🎯 Activities | 🌟 Skills | 🎨 Teaching styles | 🎂 Age groups | 📖 Handbook passages |
|:-:|:-:|:-:|:-:|:-:|
| **36** | **15** | **11** | **3** | **16** |

Friendship data is kept in a **second, separate database**. The language model cannot search it, and answers show only totals for the class.

### What it is built with

| Tool | Why it is here |
|---|---|
| 🐍 Python | The language of the project |
| 🔗 LangGraph | Passes the work from one agent to the next |
| 🗺️ Kuzu | Stores the knowledge graph in a file, with no server |
| 🧲 FastEmbed | Runs the meaning search on your computer |
| ⚡ FastAPI | Connects the web page with the agents |
| 🌐 HTML, CSS and JavaScript | The page the teacher uses |

---

## 🛟 When a child may be in danger

The app gives no activity. It tells the teacher to stay with the child, to listen, and whom to contact.

<p align="center"><img src="safety-advice.jpg" alt="Advice shown when a student may be in danger" width="560"></p>

In the project's own test, 15 of 16 danger messages were stopped. The last one was shown with a warning. **It can miss messages, so it never replaces a person.**

---

## ⚠️ Good to know

- All classes, students and scores in the app are invented.
- The results come from small tests written by the project team, without a language model.
- It works in English, for ages 6 to 18.
- Before use with real students, an educator should review the activities and a child-protection expert should review the safety gate.

---

## 📖 Words to know

| Word | Meaning |
|---|---|
| **SEL** | Social and emotional learning: handling feelings and getting on with others |
| **Agent** | A part of the program with one job |
| **Language model** | An AI that reads and writes text |
| **Embedding** | Text turned into numbers, so a computer can compare meaning |
| **Knowledge graph** | Facts stored as dots and lines, like a map |
| **RAG** | The app first finds facts, then writes the answer from them |
| **API key** | A secret password that lets the app use an AI company's model |
| **Sociogram** | A map of who chooses whom for work or play |

<div align="center">

**[⬅️ Back to the main page](../README.md)**

</div>
