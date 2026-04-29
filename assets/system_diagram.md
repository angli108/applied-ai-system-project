# Glitchy Guesser — System Architecture

```mermaid
flowchart TD
    %% ── GAMEPLAY ──────────────────────────────────────────────────────────────
    subgraph GAMEPLAY["🎮 Gameplay Flow"]
        direction LR
        A(["👤 Human Player"])
        B["Streamlit UI\nPlay Tab"]
        C["parse_guess()\nvalidate input"]
        D["check_guess()\ncompare to secret"]
        E["update_score()\ncalculate points"]
        F(["📺 Hint + Score\nDisplay"])
        A --> B --> C --> D --> E --> F
        F -->|"new guess"| A
    end

    %% ── RAG PIPELINE ─────────────────────────────────────────────────────────
    subgraph RAG["🔍 RAG — Strategy Tips"]
        direction LR
        Q["Build query\ndifficulty + outcome\n+ attempt count"]
        KB[("knowledge_base.jsonl\n10 strategy tips")]
        TF["KnowledgeBase.retrieve()\nTF-IDF cosine similarity"]
        FILTER["Filter shown tips\n(session state)"]
        TIPS(["💡 Fresh tips\ndisplayed to player"])
        Q --> TF --> FILTER --> TIPS
        KB -.->|"loaded once"| TF
    end

    %% ── RELIABILITY + SELF-CRITIQUE ───────────────────────────────────────────
    subgraph RELIABILITY["📊 Reliability Testing + Self-Critique Loop"]
        direction LR
        G(["🔬 Reliability Tab\nselect difficulty + trials"])
        H["Random Secret\ngenerator"]
        I["Binary Search\nSolver"]
        J["check_guess()\nshared logic"]
        SC["_confidence_score()\n_trial_verdict()"]
        AGG["Aggregate\nMetrics"]
        CRIT["_self_critique()\nanalyze win rate +\nflag structural limits"]
        L(["📈 Verdict + Critique\nReliable / Borderline / Unreliable"])
        G --> H --> I --> J --> SC --> AGG --> CRIT --> L
        J -->|"not solved — loop"| I
    end

    %% ── UNIT TESTING ──────────────────────────────────────────────────────────
    subgraph TESTING["🧪 Unit Testing"]
        direction LR
        M(["⚙️ pytest"])
        N["test_game_logic.py\ntest_rag_utils.py\n39 tests"]
        O["logic_utils.py\nrag_utils.py"]
        P(["✅ Pass / Fail\nReport"])
        M --> N --> O --> P
    end

    %% ── SHARED LOGIC ──────────────────────────────────────────────────────────
    D -.->|"uses"| LOGIC[("logic_utils.py\ncheck_guess · parse_guess\nupdate_score · get_range")]
    J -.->|"uses"| LOGIC
    N -.->|"tests"| LOGIC

    %% ── RAG TRIGGER ──────────────────────────────────────────────────────────
    D -->|"outcome"| Q

    %% ── LOGGER ────────────────────────────────────────────────────────────────
    GAMEPLAY  -->|"log events"| LOG[("🗂️ Logger\nlogs/app_YYYYMMDD.log")]
    RELIABILITY -->|"log verdict + metrics"| LOG
    RAG -->|"log queries"| LOG
```
