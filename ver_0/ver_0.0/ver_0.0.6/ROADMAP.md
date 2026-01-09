# Version 0.0.6 - "The Workflow Update"

## Theme
Make the module fit for heavy duty. Focus on reliability and scale.

## Core Features (P0)

### 1. Batch Job Queue
*   **Goal:** Don't freeze the UI while processing 100 files.
*   **Implementation:**
    *   Background worker thread / process.
    *   "Queue" table in SQLite database.

### 2. Cost & Token Tracking
*   **Goal:** Know how much money/resources you are burning.
*   **Implementation:**
    *   Track `prompt_tokens` and `completion_tokens` per job.
    *   Calculate estimated cost ($) for OpenAI/Anthropic providers.

### 3. Metric Exports
*   **Goal:** Simple stats export.
*   **Implementation:**
    *   "Download Stats CSV" button in the Dashboard.

## Pre-requisites
*   Must have `ver_0.0.5` (Multi-Provider) completed first.
