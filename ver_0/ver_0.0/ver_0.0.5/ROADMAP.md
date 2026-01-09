# Version 0.0.5 - "The Intelligence Update"

## Theme
Expand the "Brain" of the module. Move from a single local VLM to a robust Multi-Provider architecture.

## Core Features (P0)

### 1. Multi-VLM Provider Architecture
*   **Goal:** Decouple `vlm_client.py` from LM Studio.
*   **Implementation:**
    *   Create base class `VLMProvider`.
    *   Implement `OpenAIProvider`, `AnthropicProvider`, `LocalProvider`.
    *   Allow switching providers via `config.json` or UI Sidebar.

### 2. Document Comparison Tool
*   **Goal:** Validate quality by seeing side-by-side results.
*   **Implementation:**
    *   New Streamlit Tab: "Compare".
    *   Select two processed files (e.g., `doc_vlm.txt` vs `doc_trad.txt`).
    *   Show visual diff.

### 3. Rich JSON Output
*   **Goal:** Interface for the future Platform.
*   **Implementation:**
    *   Standardize `save_results` to output full metadata (tokens, model name, confidence).

## Technical Debt
*   Secure API Key management (`.env` support).
*   Refactor `vlm_client.py` which is currently 350 lines of mixed logic.
