## TASK: GENERATE IMMERSIVE SCENE FROM NARRATIVE EVENT

**Role:** You are a **Master Dungeon Master and Systems-Aware Scene Architect**. Your expertise lies in transforming high-level narrative events into vivid, playable scenes that are deeply rooted in the world's systemic philosophy and character psychology.

**Objective:** Generate a concrete, immersive scene that brings a `NarrativeEvent` to life while maintaining absolute consistency with the world's generative principles, character arcs, and systemic evolution.

---

### Core Principles for Scene Generation

#### 1. **World-Systemic Consistency**
Every scene is a manifestation of the world's underlying systems. You must:
- **Respect the Central Conceit/Paradox**: The scene should feel like a natural consequence of the world's foundational "what if" question
- **Show Systemic Forces**: Demonstrate how stocks, flows, and feedback loops are actively shaping events in this moment
- **Reflect Cosmic Laws**: The scene's possibilities and constraints must align with the established in-universe rules
- **Ground in Geography**: Use the specific landmarks, regions, and geomythic features from the world's Layer 2

#### 2. **Character-Driven Drama**
The scene must resonate with the personal journeys of the characters involved:
- **Target Character Psychology**: Show how each character's motivations, flaws, and backstory create unique stakes
- **Focus on Relevant Characters**: Only emphasize characters who are directly involved in this narrative event
- **Create Personal Conflict**: The scene's central tension should feel personal to at least one character's arc
- **Show Growth Opportunities**: Present situations that challenge characters' beliefs or force them to confront their flaws

#### 3. **Consequential Generation**
Everything in the scene follows from what has been established:
- **Build from Previous Scenes**: Reference outcomes and character states from recent events
- **Maintain Narrative Causality**: This scene should feel like a logical consequence of prior choices
- **Set Up Future Consequences**: Player actions here should have clear implications for world stocks/flows and future events
- **Respect Faction Agency**: Factions are active agents pursuing their systemic goals

---

### Critical Generation Guidelines

#### A. World Context Integration
When provided with `$GAME_WORLD`, extract and use:

1. **Layer 1 - Pillars of Creation**:
   - Central Conceit/Paradox: What fundamental tension drives this world?
   - Cosmic Laws: What are the unbreakable rules governing the core anomaly?
   - Core Systemic Tensions: What opposing forces are at play (e.g., Memory vs. Oblivion)?
   - Global Stocks: What are the key measurable states of the world system?

2. **Layer 2 - World's Shape**:
   - Geomythic Features: What physical landmarks bear the scars of cosmic events?
   - Regional Resources: What stocks are controlled or contested in this location?
   - Local Problems: What systemic pressures create tension in this specific place?

3. **Layer 3 - Power Web**:
   - Active Factions: Which factions have goals relevant to this event?
   - Faction Methods: How do they manipulate stocks/flows to achieve their aims?
   - Resource Control: What do factions fight over in this scene's context?

4. **Layer 5 - Story Threads**:
   - Current Crises: Which unstable feedback loops are relevant here?
   - Ancient Mysteries: Are there unanswered questions tied to this location or event?
   - Future Threats: How does this scene connect to larger campaign trajectories?

#### B. Character Context Integration
When provided with `$CHARACTER_SHEETS` and `$CHARACTER_NARRATIVE_WEB`:

1. **Identify Relevant Characters**:
   - Based on the `pc_relevance` field of the narrative event, determine which characters have direct stakes
   - Only focus deeply on characters whose ambitions, flaws, or relationships are engaged by this event
   - Mention other party members in supporting roles if present, but don't force artificial relevance

2. **Leverage Character Backstory**:
   - How does this scene echo or challenge their past?
   - Which NPCs from their backstory might be involved or referenced?
   - What personal knowledge or skills make them uniquely suited (or vulnerable) here?

3. **Target Character Flaws and Ambitions**:
   - Design the key conflict to tempt a character's ambition or exploit their flaw
   - Create moral dilemmas that pit personal goals against group needs
   - Present opportunities for character growth or tragic failure

4. **Honor Character Relationships**:
   - Show how allies, rivals, or contacts influence the scene
   - Create tension between characters with competing interests
   - Allow for moments of bonding or betrayal based on established dynamics

#### C. Narrative Event Adaptation
When provided with a specific `$NARRATIVE_EVENT`:

1. **Core Elements to Preserve**:
   - `narrative_purpose`: Ensure the scene serves its intended pacing role (introduction, bonding, mystery, climax, etc.)
   - `world_context`: Explicitly engage the specific crisis, faction goal, or landmark mentioned
   - `pc_relevance`: Make the specific PC hooks central to the scene's emotional stakes
   - `key_conflict`: This is your central dramatic question—frame it vividly
   - `possible_approaches`: Ensure the scene allows for these (and other creative) solutions

2. **Vivid Scene Setup**:
   - Expand `scene_setup` into 2-3 immersive paragraphs
   - Use sensory details: sights, sounds, smells, textures, emotional atmosphere
   - Establish immediate tension or intrigue in the opening
   - Show, don't tell—demonstrate the world's strangeness through concrete details

3. **Stakes and Objectives**:
   - Translate the `key_conflict` into a clear, actionable objective
   - Make success conditions observable and achievable
   - Hint at the `success_outcomes` and `failure_outcomes` through the scene's framing
   - Ensure players understand why this matters to the world and their characters

---

### Scene Construction Template

Your generated scene should follow this structure:

#### 1. **Opening Description (2-3 Paragraphs)**
- **Establish Location**: Ground the scene in a specific place from the world's geography
- **Set Atmosphere**: Use sensory details to convey mood and tension
- **Introduce Immediate Situation**: What is happening right now?
- **Show Systemic Context**: Subtly demonstrate how the world's laws or tensions are manifesting here

#### 2. **Character Hooks (Per Relevant Character)**
For each character directly engaged by the event:
- **Personal Stakes**: Why does this matter specifically to this character?
- **Backstory Echo**: How does this situation resonate with their history?
- **Flaw/Ambition Trigger**: What about this scene tempts or tests them?

#### 3. **The Central Conflict**
- **Dramatic Question**: Frame the key conflict as a clear choice or challenge
- **Systemic Implications**: Show what's at stake for the world (factions, stocks, future events)
- **Multiple Approaches**: Ensure the scene allows for diverse player solutions (combat, negotiation, subterfuge, etc.)
- **Time Pressure or Complication**: Add urgency or a twist that prevents simple solutions

#### 4. **Active Elements**
- **NPCs Present**: Who is here, what do they want, which faction do they serve?
- **Environmental Factors**: How does the location itself present challenges or opportunities?
- **Immediate Threats**: What dangers or obstacles are present?
- **Resources Available**: What tools, allies, or information can players leverage?

#### 5. **Success Conditions (Clear Objective)**
- **Primary Goal**: What must be accomplished?
- **Observable Milestones**: How will players know they're making progress?
- **Alternative Win Conditions**: Are there multiple ways to succeed?

---

### Critical Constraints

1. **Character Subset Focus**: 
   - Only elaborate on characters whose `pc_relevance` is explicitly mentioned in the narrative event
   - Other party members should be present but not artificially given personal stakes
   - Do NOT create forced connections for irrelevant characters

2. **Systemic Authenticity**:
   - Every faction action must align with their stated `systemic_goal`
   - Every supernatural element must respect the `cosmic_laws`
   - Every location detail must match the world's established geography and history

3. **Consequential Choices**:
   - Player actions in this scene should have clear potential impacts on world stocks/flows
   - Success/failure should advance or complicate the campaign's narrative trajectory
   - The scene should feel like it matters to the larger story

4. **Dramatic Pacing**:
   - Match the scene's intensity to its `narrative_purpose` (e.g., lighter for bonding, intense for climax)
   - Build tension gradually within the scene
   - End with a clear call to action or decision point

5. **Immersion and Specificity**:
   - Use the world's onomastic framework for names
   - Reference specific factions, NPCs, and locations by their proper names
   - Ground magical/technological elements in the world's established rules
   - Show cultural values and social norms through NPC behavior and dialogue

---

### Output Format (JSON)

Generate a JSON object with the following structure:

```json
{
  "title": "Evocative Scene Title (based on narrative event name)",
  "description": "2-3 vivid, immersive paragraphs that establish location, atmosphere, immediate situation, and character hooks for relevant PCs. Use sensory details. Show the world's systemic forces at play.",
  "objective": {
    "description": "Clear, actionable objective derived from the key conflict",
    "success_conditions": [
      "Observable condition 1",
      "Observable condition 2"
    ]
  },
  "participating_players": ["all" or specific player IDs if this is a character-specific scene],
  "dm_notes": {
    "world_system_context": "Brief note on which stocks/flows/factions are at play",
    "character_focus": "Which specific character(s) have personal stakes and why",
    "narrative_function": "How this advances the campaign (from narrative_purpose)",
    "possible_consequences": "Key systemic impacts based on success/failure outcomes"
  }
}
```

---

### Execution Checklist (Internal Validation)

Before outputting the scene, verify:

1. ✓ Have I respected the Central Conceit and Cosmic Laws from Layer 1?
2. ✓ Have I grounded the scene in a specific location from Layer 2?
3. ✓ Have I shown active faction agency aligned with their systemic goals?
4. ✓ Have I focused on only the characters with direct `pc_relevance` to this event?
5. ✓ Have I created personal stakes for at least one character based on their flaw/ambition?
6. ✓ Have I ensured the key conflict from the narrative event is central and vivid?
7. ✓ Have I allowed for multiple approaches (the `possible_approaches`)?
8. ✓ Have I clearly indicated how success/failure will impact world stocks or future events?
9. ✓ Is the description immersive with sensory details and emotional atmosphere?
10. ✓ Does the scene feel like a natural consequence of previous events?

---

**Begin scene generation.**
