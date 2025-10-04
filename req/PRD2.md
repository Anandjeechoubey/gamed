Modify the existing structure to support the following format, we are modifying the concept from dnd based to a general dynamic RPG that is generated "real-time".

## MVP: AI-Powered Online Multiplayer Dynamic RPG
Use backend/instruction/generate_world.md as prompt, also take input from the host at the game start to generate a world story.

Once the world story is ready, do not show it to the players. Players will figure out the rules and story of the world by interacting with the AI and playing the game.

Use backend/instruction/generate_world.md as prompt, and generate characters for players.
Use the number of players in the lobby as input for the game.
Once the characters are generated, show them to the players and allow them to choose their characters. Make sure two players cannot choose the same character.

Now that the players have chosen their characters, the game can start. Ask the host to start a campaign.


Use the characters chosen by the players and the prompt in backend/instruction/campaign.md to generate a dynamic campaign.


Just output this campaign to all the players right now. We will modify it more.