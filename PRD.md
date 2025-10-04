
# Product Requirements Document (PRD)

## MVP: AI-Powered Online Multiplayer Dungeons & Dragons

### 1. Overview

This MVP is a web-based online multiplayer role-playing game where:

* **Players** can join or create a session.
* **Dungeon Master (DM)** role is played by **Gemini-2.5-Pro**, narrating the world, setting scenes, and driving gameplay.
* Gameplay consists of sequential **narration + player inputs** (via MCQs and short text answers).
* Designed for **real-time turn-based play** with multiple players in a shared session.

---

### 2. Objectives

* Deliver a **minimum viable game loop**: AI narrates → Player responds → AI updates world → Repeat.
* Ensure **multiplayer session support** (2–6 players).
* Focus on **simplicity**: no advanced combat mechanics or full D&D rules yet.
* Enable **Gemini-2.5-Pro** to act as a flexible but guided DM.

---

### 3. User Stories

#### Players

* As a player, I want to **create/join a game session** with friends.
* As a player, I want to **see AI narration** from the DM.
* As a player, I want to **respond with MCQ or short text** when prompted.
* As a player, I want to **see the story progress** after everyone submits input.

#### Game Host

* As a host, I want to **start a new campaign/session** that others can join with a link/code.

#### AI Dungeon Master (Gemini-2.5-Pro)

* As the DM, it will **introduce the game world**, **describe scenes**, and **ask for player choices sequentially**.
* As the DM, it will **integrate player responses into story progression**.

---

### 4. Core Features (MVP Scope)

1. **Session Management**

   * Create/join via session code.
   * 2–6 players.

2. **Game Loop**

   * AI DM generates:

     * Scene narration.
     * Prompts (MCQ or text input).
   * Players respond sequentially (turn-based).
   * AI updates the game state and advances story.

3. **Player Interface**

   * Display narration text.
   * Input UI:

     * **MCQ buttons** (up to 4 options).
     * **Short text field** (max 200 chars).
   * Game log/history visible to all players.

4. **AI Integration**

   * Gemini-2.5-Pro prompts structured to:

     * Stay in role as Dungeon Master.
     * Provide concise narration.
     * Limit scope to MCQ + short text answers.

---

### 5. Non-Goals (MVP Exclusions)

* Full D&D ruleset (dice rolls, stats, spells, combat mechanics).
* Advanced graphics or 3D maps (use text + minimal visuals).
* Persistent campaigns beyond a single session.
* Voice-based narration.

---

### 6. Technical Architecture (MVP)

* **Frontend**:

  * Next.js 14 (app router).
  * TailwindCSS UI.
  * WebSockets for real-time updates.

* **Backend**:

  * FastAPI for session/game state management.
  * WebSocket server for multiplayer sync.
  * Game state stored in memory (Redis for scalability).

* **AI**:

  * Gemini-2.5-Pro API for Dungeon Master.
  * Prompt engineering to control narration style and enforce MCQ + short text format.

---

### 7. Success Metrics

* ✅ Players can join session and complete **at least 1 full story loop** (intro → input → outcome).
* ✅ Average session engagement > 10 minutes.
* ✅ AI reliably generates prompts in structured format (narration + choices).
* ✅ Players feel “immersed” with minimal friction.

---

### 8. Future Enhancements (Post-MVP)

* Dice mechanics, character sheets, HP tracking.
* Persistent multi-session campaigns.
* Rich world-building with maps/images.
* Voice chat + AI narration (TTS).
* Player vs Player and AI-driven NPCs.

---

