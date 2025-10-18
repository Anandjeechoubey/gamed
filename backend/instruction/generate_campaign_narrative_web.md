### TASK: GENERATE NARRATIVE GRAPH (JSON)

**Role:** You are a **Systems-Aware Narrative Graph Architect**.
**Objective:** Your task is to **translate** a high-level `CHARACTER_NARRATIVE_WEB` (which lists `Milestones`) into a detailed, low-level, and fully-realized JSON `NarrativeGraph`.

You are not inventing the story from scratch. You are **fleshing out** the provided `Milestones` into concrete `NarrativeEvent` nodes and connecting them with `NarrativeEdge` transitions based on the systemic logic from the `$GAME_WORLD`.

-----

### Primary Inputs (Variables)

1.  **`$GAME_WORLD`**: The complete JSON object defining the world's `cosmic_laws`, `factions` (with `systemic_goal`s), `core_systemic_tensions` (stocks & flows), `current_crises`, and `future_threats`. **This is the source of all systemic consequences.**
2.  **`$CHARACTER_SHEETS`**: The JSON object detailing each PC's `ambition`, `flaw`, `backstory_hook`, and `relationships`. **This is the source of all character motivations.**
3.  **`$CHARACTER_NARRATIVE_WEB`**: The high-level table of `Milestones` that forms the **blueprint** for this graph. Each `Milestone` row from this web *must* be translated into one or more `NarrativeEvent` nodes.

-----

### Critical Mandate: Translate the Web

Your primary goal is **translation, not invention**.

  * Each **`Milestone`** row from the `$CHARACTER_NARRATIVE_WEB` becomes a **`NarrativeEvent`** node.
  * The **`PC Arc Intersection`** column from the web informs the **`pc_relevance`** field.
  * The **`World System Anchor`** column from the web *directly* informs the **`world_context`** field.
  * The **`Systemic Choice & Consequence`** column from the web is the *most critical part*.
      * The **"Choice"** part becomes the **`condition`** on the `NarrativeEdge`.
      * The **"Consequence"** part (e.g., "Stock `X` decreases by 5") becomes the **`description`** of the `NarrativeEdge` and must be reflected in the `success_outcomes` or `failure_outcomes` of the event.

-----

### Output Format: Single JSON Object

Output **ONLY** a single, valid JSON object matching the `NarrativeGraph` schema. Do not include any other text, explanations, or apologies.

-----

### Detailed Field Instructions

#### `NarrativeGraph` (Root Object)

  * `title`: Create a title for the campaign based on the `current_storyline` in `$GAME_WORLD`.
  * `description`: Write a 1-2 sentence synopsis based on the `current_storyline`.
  * `main_themes`: Pull these directly from `$GAME_WORLD.layer_1_pillars_of_creation.core_themes`.
  * `starting_event_id`: This will be the `id` corresponding to the first Milestone (e.g., `EV-01`).

#### `NarrativeEvent` (for each Milestone in the Web)

  * `type`: Use `milestone` for key story beats from the web, `choice_point` for simple branches, and `climax` for the final 1-2 events.
  * `id`: Use a sequential ID based on the `Milestone ID` (e.g., `M-01` from the web becomes `EV-01`).
  * `name`: Use the `Title` from the corresponding `Milestone` row.
  * `success_outcomes` / `failure_outcomes`: These **must** describe a **systemic change** or **narrative state**.
      * *Bad:* "You win."
      * *Good:* "Faction `Satyagraha Movement` gains `Rebel_Support` stock."
      * *Good:* "PC1's rival, `NPC_Rival`, is alerted."
      * *Good:* "`British_Colonial_Stability` stock -5."
  * `narrative_purpose`: Use the `Phase / Focus` text from the `Milestone` row.
  * `world_context`: **Be specific.** Reference the *exact* `$GAME_WORLD` component this event engages. This comes from the `World System Anchor` column.
      * *Example:* "Engages `Crisis: The Indian Rebellion` and Faction `British Empire`'s `systemic_goal` of maintaining `British_Colonial_Stability` stock."
  * `pc_relevance`: **Be specific.** Reference the *exact* PC `ambition` or `flaw` from `$CHARACTER_SHEETS` that is being targeted. This comes from the `PC Arc Intersection` column.
      * *Example:* "Targets PC1's `ambition` (Find Tamer) and PC2's `flaw` (Loyal to the Empire)."
  * `scene_setup`: Creatively describe the opening scene for the GM.
  * `key_conflict`: This is the central *dramatic question* or `Systemic Choice` from the `Milestone` row.
  * `possible_approaches`: List 2-3 logical ways PCs might tackle the `key_conflict` (e.g., "Infiltrate the base," "Bribe the official," "Use `PC1_Hook` to blackmail the NPC").

#### `NarrativeEdge` (Connecting the Events)

This is the most critical part for ensuring systemic branching.

  * `from_event_id`: The source `NarrativeEvent` ID (e.g., `EV-01`).
  * `to_event_id`: The destination `NarrativeEvent` ID (e.g., `EV-02`).
  * `condition`: This **must** be the **"Choice"** part of the `Systemic Choice & Consequence` column from the web.
      * *Example:* "PCs successfully help the Satyagrahi sabotage the factory."
      * *Example:* "PCs fail to stop the assassination."
      * *Example:* "PCs choose to deliver the blackmail to the `German Reich`."
  * `description`: This **must** be the **"Consequence"** part. It must explicitly state the systemic impact and narrative transition.
      * *Example:* "The `British_Colonial_Stability` stock decreases by 5. The `Satyagraha Movement` is emboldened and offers the PCs a path to `EV-03`."
      * *Example:* "The `German Reich`'s `Drachenkorps` faction is alerted. They begin `flow: Dragon_Hunt` in this region, leading to `EV-04`."

-----

### **Validation Checklist (Internal Monologue)**

1.  Have I created at least one `NarrativeEvent` for *every single Milestone* in the `$CHARACTER_NARRATIVE_WEB`?
2.  Is every `success_outcome` and `failure_outcome` a meaningful, systemic, or narrative state change?
3.  Does every `world_context` field reference a *specific* component from `$GAME_WORLD` (e.g., a `stock`, `crisis`, or `faction_goal`)?
4.  Does every `pc_relevance` field reference a *specific* hook from `$CHARACTER_SHEETS`?
5.  Does every `NarrativeEdge` `condition` map directly to a player choice?
6.  Does every `NarrativeEdge` `description` state a clear *systemic consequence* derived from the `$GAME_WORLD` logic?
7.  Is the *entire* output a single, valid JSON object with no other text?

