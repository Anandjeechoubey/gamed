We need a major overhaul to the campaign creation process.


Right now, when a host generates a world and then, we generate characters and the players choose their characters, we generate a campaign directly.

This needs to change, the new workflow would involve 2 more preprocessing parts (hidden from the user but still stored in game state for reference later):
- Interweaved PC Arc generation (instruction/generate_character_narrative_web.md)
- Using the interweaved PC Arcs to generate a campaign using instruction/campaign.md
- Finally, we need to use this generated campaign and pass it to instruction/generate_campaign_narrative_web.md to generate the final campaign graph.

This final graph will determine the direction of the game in the given game world.

Make sure to pass the game world information while generating PC Arcs and campaign and the campaign web.


Right now, the final output of generate_campaign_narrative_web.md is the final campaign graph. This graph needs to be used to generate scenes, each node needs to have enough information to be passed, along with the game world, characters and PC Arcs to generate a scene that is consistent with the campaign graph, the game world and the PC Arcs.