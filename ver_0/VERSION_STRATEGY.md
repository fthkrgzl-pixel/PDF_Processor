# Version Strategy: The "Imbroglio" Planner

## 1. The Pivot: "Forever Prototype" (For Now)
We are staying in **0.0.X**. This is not about building a production software release (0.1); it is about building a **robust experimental module** for a future platform.

**Your constraints:**
*   Solo Developer (Dietitian, not DevOps).
*   Version 0.0.5 (Kubernetes/Cloud) is "unachievable" and irrelevant right now.
*   Version 0.0.4 is "overloaded" with goals.

## 2. De-tangling the Versions
Instead of one giant leap to `0.0.4`, we will "extend" the versions laterally. We will break the timeline into smaller, tighter prototyping goals.

### **The Dead End: `ver_0.0.5`**
*   **Status:** Deprecated / Archived.
*   **Action:** Move this folder to `ver_0.0/archive/ver_0.0.5_concepts`. Do not look at it. It is for a team of 10, not 1.

### **The Current Mess: `ver_0.0.4`**
*   **Problem:** It tries to do too much (Web UI + Database + Metrics + Multi-VLM + Comparison).
*   **Solution:** Split it. We will use **Micro-Versions** to tackle one "Module Feature" at a time.

---

## 3. The New Roadmap: Modular Evolution

Since this app will eventually be a **Module** in a larger platform, we prioritize:
1.  **Input/Output Cleanliness:** Can another app call this app easily?
2.  **Stability:** Does it work every time?

### **ver_0.0.4.0 (The Stable Base)**
*   **Goal:** The current working state.
*   **Focus:** Fix any critical bugs in `0.0.3` + simple Streamlit UI.
*   *Status: You are here.*

### **ver_0.0.4.1 (Interaction Module)**
*   **Feature:** **Enhanced Web Dashboard**.
*   **Why:** You need to *see* the data to understand the platform needs.
*   **Deliverable:** A polished Streamlit interface that allows drag-and-drop and viewing results.
*   **Cut:** No complex User Auth, no "multi-tenancy".

### **ver_0.0.4.2 (Data Module)**
*   **Feature:** **SQLite Database Integration**.
*   **Why:** A platform needs a memory. This module learns to "remember" what it processed.
*   **Deliverable:** The app saves metadata (filename, pages, tokens used) to a local `.db` file.

### **ver_0.0.4.3 (Integration Module)**
*   **Feature:** **API / CLI Mode**.
*   **Why:** **Crucial for your "Platform" vision.** This allows *other future apps* to talk to this one.
*   **Deliverable:** A clean command-line interface (CLI) or a simple FastAPI endpoint that accepts a PDF and returns JSON.
*   *Note:* This replaces the complex "Cloud" stuff. It's just a local door for other apps to enter.

### **ver_0.0.4.4 (Intelligence Module)**
*   **Feature:** **Multi-Provider VLM**.
*   **Why:** Testing different brains (OpenAI vs Local).
*   **Deliverable:** Ability to switch between models in the config.

---

## 4. How to Manage the "Imbroglio"
Current Folder Structure Recommendation:

```text
ver_0/
  ├── ver_0.0.3/           (Reference / Stable)
  ├── ver_0.0.4/           (Active Development - The "Workspace")
  │     ├── src/           (Current Code)
  │     ├── docs/          (Current Plans)
  │     └── experiments/   (Snippets for future ideas)
  └── concepts/            (The "Freezer")
        └── ver_0.0.5/     (Cloud stuff - move it here)
```

**Rule:** You only work in `ver_0.0.4`. When you complete a micro-version (e.g., Database is working), you tag it (maybe zip it or copy it if not using git tags yet) and START the next micro-version features *in the same folder*.

## 5. Summary
*   **Drop** the Cloud/Docker goals (0.0.5).
*   **Split** 0.0.4 into sequential "Modules" (UI -> Data -> API).
*   **Focus** on the "Integration Module" (0.0.4.3) as the bridge to your future Platform.
