"use client";

import { useEffect, useState, use } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { WebSocketClient } from "@/lib/websocket";
import {
  Player,
  GameTurn,
  WSMessage,
  PlayerStatus,
} from "@/lib/types";
import PlayerList from "@/components/PlayerList";
import NarrationDisplay from "@/components/NarrationDisplay";
import PromptInput from "@/components/PromptInput";
import { Copy, Check, Loader2, Play } from "lucide-react";

interface PageProps {
  params: Promise<{ sessionId: string }>;
}

export default function GamePage({ params }: PageProps) {
  const resolvedParams = use(params);
  const sessionId = resolvedParams.sessionId;
  const router = useRouter();

  const [playerId, setPlayerId] = useState<string>("");
  const [playerName, setPlayerName] = useState<string>("");
  const [userHandle, setUserHandle] = useState<string>("");
  const [players, setPlayers] = useState<Player[]>([]);
  const [hostId, setHostId] = useState<string>("");
  const [gameStatus, setGameStatus] = useState<"waiting" | "world_generated" | "character_selection" | "ready" | "active" | "completed">("waiting");
  const [currentTurn, setCurrentTurn] = useState<GameTurn | null>(null);
  const [connected, setConnected] = useState(false);
  const [copied, setCopied] = useState(false);
  const [submittedCount, setSubmittedCount] = useState(0);
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const [ws, setWs] = useState<WebSocketClient | null>(null);
  const [worldInput, setWorldInput] = useState("");
  const [availableCharacters, setAvailableCharacters] = useState<any[]>([]);
  const [selectedCharacter, setSelectedCharacter] = useState<string | null>(null);
  const [isGeneratingWorld, setIsGeneratingWorld] = useState(false);
  const [characterSelections, setCharacterSelections] = useState<Record<string, string>>({});  // playerId -> characterId
  const [viewingPlayer, setViewingPlayer] = useState<string | null>(null);
  const [campaignNarrative, setCampaignNarrative] = useState<string | null>(null);
  const [isLockingSelections, setIsLockingSelections] = useState(false);
  const [isEndingGame, setIsEndingGame] = useState(false);

  useEffect(() => {
    // Get player info from localStorage
    const storedPlayerId = localStorage.getItem("playerId");
    const storedPlayerName = localStorage.getItem("playerName");
    const storedSessionId = localStorage.getItem("sessionId");
    const storedUserHandle = localStorage.getItem("userHandle");

    if (!storedPlayerId || !storedPlayerName || storedSessionId !== sessionId || !storedUserHandle) {
      router.push("/");
      return;
    }

    setPlayerId(storedPlayerId);
    setPlayerName(storedPlayerName);
    setUserHandle(storedUserHandle);

    // Fetch session details and restore state
    const loadSessionState = async () => {
      try {
        const session = await api.getSession(sessionId);
        setPlayers(session.players);
        setHostId(session.host_id);
        setGameStatus(session.status as any);
        
        // Restore available characters if they exist
        if (session.available_characters && session.available_characters.length > 0) {
          setAvailableCharacters(session.available_characters);
        }
        
        // Restore campaign narrative if it exists
        if (session.campaign) {
          setCampaignNarrative(session.campaign);
        }
        
        // Restore character selections from players
        const selections: Record<string, string> = {};
        session.players.forEach((player: any) => {
          if (player.character) {
            selections[player.id] = player.character.id;
            // Use storedPlayerId directly to avoid state timing issues
            if (player.id === storedPlayerId) {
              setSelectedCharacter(player.character.id);
            }
          }
        });
        setCharacterSelections(selections);
        
        console.log("Session details restored:", {
          status: session.status,
          hasCharacters: (session.available_characters?.length || 0) > 0,
          hasCampaign: !!session.campaign,
          players: session.players.length
        });
      } catch (error) {
        console.error("Failed to fetch session:", error);
      }
    };
    
    loadSessionState();

    // Setup WebSocket connection
    const websocket = new WebSocketClient(
      sessionId,
      storedPlayerId,
      handleWebSocketMessage,
      () => setConnected(true),
      () => setConnected(false)
    );

    websocket.connect();
    setWs(websocket);

    return () => {
      console.log("Cleaning up WebSocket connection");
      websocket.disconnect();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId]);

  const handleWebSocketMessage = (message: WSMessage) => {
    console.log("WebSocket message received:", message);

    switch (message.type) {
      case "player_joined":
        console.log("Player joined event:", message.player);
        setPlayers((prev) => {
          const newPlayers = [...prev, message.player];
          console.log("Updated players list:", newPlayers);
          return newPlayers;
        });
        break;

      case "player_disconnected":
        setPlayers((prev) =>
          prev.filter((p) => p.id !== message.player_id)
        );
        break;

      case "game_started":
        setGameStatus("active");
        setCurrentTurn(message.turn);
        setHasSubmitted(false);
        setSubmittedCount(0);
        break;

      case "player_submitted":
        setSubmittedCount(message.submitted_count);
        if (message.player_id === playerId) {
          setHasSubmitted(true);
        }
        break;

      case "next_turn":
        setCurrentTurn(message.turn);
        setHasSubmitted(false);
        setSubmittedCount(0);
        // Reset all player statuses
        setPlayers((prev) =>
          prev.map((p) => ({ ...p, status: PlayerStatus.ACTIVE }))
        );
        break;

      case "connected":
        console.log("Connected to game session");
        break;

      case "world_generated":
        console.log("World generated, characters:", message.characters);
        setAvailableCharacters(message.characters || []);
        setGameStatus("character_selection");
        break;

      case "character_selected":
        console.log("Character selected:", message);
        setCharacterSelections(prev => ({
          ...prev,
          [message.player_id]: message.character.id
        }));
        // Keep players in CHARACTER_SELECTION status until host locks
        break;

      case "selections_locked":
        console.log("Selections locked");
        setGameStatus("ready");
        // Update all players to READY status
        setPlayers(prev => prev.map(p => ({ ...p, status: PlayerStatus.READY })));
        break;

      case "campaign_started":
        console.log("Campaign started", message);
        setGameStatus("active");
        if (message.campaign) {
          setCampaignNarrative(message.campaign);
        }
        break;

      case "game_completed":
        console.log("Game completed", message);
        setGameStatus("completed");
        alert(message.message || "Game has been completed by the host");
        router.push("/dashboard");
        break;
    }
  };

  const handleGenerateWorld = async () => {
    if (!worldInput.trim()) {
      alert("Please enter some world description");
      return;
    }
    setIsGeneratingWorld(true);
    try {
      await fetch(`http://localhost:8000/api/sessions/${sessionId}/world`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ host_input: worldInput }),
      });
      console.log("World generation started");
    } catch (error) {
      console.error("Failed to generate world:", error);
      alert("Failed to generate world. Please try again.");
    } finally {
      setIsGeneratingWorld(false);
    }
  };

  const handleSelectCharacter = async (characterId: string) => {
    try {
      await fetch(`http://localhost:8000/api/sessions/${sessionId}/select_character`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          player_id: playerId, 
          character_id: characterId,
          user_handle: userHandle 
        }),
      });
      setSelectedCharacter(characterId);
      console.log("Character selected:", characterId);
    } catch (error) {
      console.error("Failed to select character:", error);
      alert("Failed to select character. Please try again.");
    }
  };

  const handleLockSelections = async () => {
    setIsLockingSelections(true);
    try {
      await fetch(`http://localhost:8000/api/sessions/${sessionId}/lock_selections`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });
      console.log("Selections locked");
    } catch (error) {
      console.error("Failed to lock selections:", error);
      alert("Failed to lock selections. Please try again.");
    } finally {
      setIsLockingSelections(false);
    }
  };

  const handleStartCampaign = async () => {
    try {
      await api.startGame(sessionId);
      console.log("Campaign generation started");
    } catch (error) {
      console.error("Failed to start campaign:", error);
      alert("Failed to start campaign. Please try again.");
    }
  };

  const handleSubmitResponse = async (response: string) => {
    try {
      await api.submitResponse(sessionId, {
        player_id: playerId,
        response,
      });
    } catch (error) {
      console.error("Failed to submit response:", error);
    }
  };

  const handleEndGame = async () => {
    if (!confirm("Are you sure you want to end this game? All players will be notified.")) {
      return;
    }

    setIsEndingGame(true);
    try {
      await api.completeGame(sessionId);
      alert("Game has been completed! Redirecting to dashboard...");
      router.push("/dashboard");
    } catch (error) {
      console.error("Failed to end game:", error);
      alert("Failed to end game. Please try again.");
    } finally {
      setIsEndingGame(false);
    }
  };

  const copySessionCode = () => {
    navigator.clipboard.writeText(sessionId);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const isHost = playerId === hostId;

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="bg-gray-800 rounded-lg p-6 mb-6 shadow-lg">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-white mb-2">
                D&D AI Adventure
              </h1>
              <div className="flex items-center gap-3">
                <span className="text-gray-300">Session Code:</span>
                <code className="bg-gray-700 px-3 py-1 rounded text-purple-400 font-mono text-lg">
                  {sessionId}
                </code>
                <button
                  onClick={copySessionCode}
                  className="p-2 bg-gray-700 hover:bg-gray-600 rounded transition-colors"
                  title="Copy session code"
                >
                  {copied ? (
                    <Check className="w-4 h-4 text-green-400" />
                  ) : (
                    <Copy className="w-4 h-4 text-gray-400" />
                  )}
                </button>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div
                className={`flex items-center gap-2 px-3 py-2 rounded-lg ${
                  connected ? "bg-green-900/50 text-green-400" : "bg-red-900/50 text-red-400"
                }`}
              >
                <div
                  className={`w-2 h-2 rounded-full ${
                    connected ? "bg-green-400" : "bg-red-400"
                  }`}
                />
                <span className="text-sm font-medium">
                  {connected ? "Connected" : "Disconnected"}
                </span>
              </div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Game Area */}
          <div className="lg:col-span-2 space-y-6">
            {gameStatus === "waiting" && (
              <div className="bg-gray-800 rounded-lg p-8 shadow-lg">
                <h2 className="text-2xl font-bold text-white mb-4">
                  Waiting for Players...
                </h2>
                <p className="text-gray-300 mb-6">
                  Share the session code with your friends to join the adventure!
                </p>
                {isHost && players.length >= 1 ? (
                  <div className="space-y-4">
                    <h3 className="text-xl font-bold text-white">Generate Your World</h3>
                    <textarea
                      value={worldInput}
                      onChange={(e) => setWorldInput(e.target.value)}
                      placeholder="Describe the world you want to create... (e.g., 'A dark medieval fantasy world with dragons and magic')"
                      className="w-full px-4 py-3 bg-gray-700 text-white rounded-lg border-2 border-gray-600 focus:border-purple-500 focus:outline-none min-h-[120px]"
                    />
                    <button
                      onClick={handleGenerateWorld}
                      disabled={isGeneratingWorld || !worldInput.trim()}
                      className="bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-bold py-3 px-8 rounded-lg transition-colors flex items-center justify-center gap-2 mx-auto"
                    >
                      {isGeneratingWorld ? (
                        <>
                          <Loader2 className="w-5 h-5 animate-spin" />
                          Generating World...
                        </>
                      ) : (
                        <>
                          <Play className="w-5 h-5" />
                          Generate World & Characters
                        </>
                      )}
                    </button>
                  </div>
                ) : (
                  <p className="text-yellow-400">
                    {isHost ? "Ready to start when you are!" : "Waiting for host to generate the world..."}
                  </p>
                )}
              </div>
            )}

            {gameStatus === "character_selection" && (
              <div className="bg-gray-800 rounded-lg p-8 shadow-lg">
                <h2 className="text-2xl font-bold text-white mb-4">
                  Choose Your Character
                </h2>
                <p className="text-gray-300 mb-6">
                  {isHost 
                    ? "Players can change their selection. Lock when everyone is ready."
                    : "You can change your selection anytime before the host locks."}
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
                  {availableCharacters.map((character) => {
                    const isMySelection = selectedCharacter === character.id;
                    const takenByPlayerId = Object.keys(characterSelections).find(
                      pid => characterSelections[pid] === character.id
                    );
                    const takenByPlayer = takenByPlayerId 
                      ? players.find(p => p.id === takenByPlayerId)
                      : null;
                    const isTaken = takenByPlayer && takenByPlayerId !== playerId;
                    
                    return (
                      <div
                        key={character.id}
                        onClick={() => !isTaken && handleSelectCharacter(character.id)}
                        className={`p-6 rounded-lg border-2 transition-all ${
                          isMySelection
                            ? "border-green-500 bg-green-900/20 cursor-pointer hover:border-green-400"
                            : isTaken
                            ? "border-red-500 bg-red-900/10 cursor-not-allowed opacity-75"
                            : "border-gray-600 bg-gray-700 hover:border-purple-500 cursor-pointer"
                        }`}
                      >
                        <div className="flex justify-between items-start mb-2">
                          <h3 className="text-xl font-bold text-white">{character.name}</h3>
                          {isTaken && (
                            <span className="text-xs text-red-400 bg-red-900/30 px-2 py-1 rounded">
                              Taken by {takenByPlayer?.name}
                            </span>
                          )}
                          {isMySelection && (
                            <span className="text-xs text-green-400 bg-green-900/30 px-2 py-1 rounded">
                              Your Choice ✓
                            </span>
                          )}
                        </div>
                        <p className="text-gray-300 mb-3">{character.description}</p>
                        <div className="space-y-1 text-sm">
                          <p className="text-purple-400">
                            <strong>Class:</strong> {character.attributes?.class || "Unknown"}
                          </p>
                          <p className="text-blue-400">
                            <strong>Specialty:</strong> {character.attributes?.specialty || "Unknown"}
                          </p>
                          <p className="text-gray-400 italic mt-2">{character.backstory}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>
                
                {/* Host Lock Button */}
                {isHost && (
                  <div className="text-center">
                    <button
                      onClick={handleLockSelections}
                      disabled={isLockingSelections || Object.keys(characterSelections).length !== players.length}
                      className="bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-bold py-3 px-8 rounded-lg transition-colors"
                    >
                      {isLockingSelections ? (
                        <>
                          <Loader2 className="w-5 h-5 animate-spin inline mr-2" />
                          Locking...
                        </>
                      ) : (
                        <>Lock Selections & Continue</>
                      )}
                    </button>
                    {Object.keys(characterSelections).length !== players.length && (
                      <p className="text-yellow-400 text-sm mt-2">
                        Waiting for all players to select ({Object.keys(characterSelections).length}/{players.length})
                      </p>
                    )}
                  </div>
                )}
              </div>
            )}

            {gameStatus === "ready" && (
              <div className="bg-gray-800 rounded-lg p-8 text-center shadow-lg">
                <h2 className="text-2xl font-bold text-white mb-4">
                  All Players Ready!
                </h2>
                <p className="text-gray-300 mb-6">
                  Everyone has chosen their characters. Time to begin the adventure!
                </p>
                {isHost && (
                  <button
                    onClick={handleStartCampaign}
                    className="bg-purple-600 hover:bg-purple-700 text-white font-bold py-3 px-8 rounded-lg transition-colors flex items-center justify-center gap-2 mx-auto"
                  >
                    <Play className="w-5 h-5" />
                    Start Campaign
                  </button>
                )}
                {!isHost && (
                  <p className="text-yellow-400">
                    Waiting for host to start the campaign...
                  </p>
                )}
              </div>
            )}

            {gameStatus === "active" && campaignNarrative && (
              <div className="bg-gray-800 rounded-lg p-8 shadow-lg">
                <h2 className="text-3xl font-bold text-white mb-6 text-center">
                  Your Campaign Story
                </h2>
                <div className="prose prose-invert max-w-none">
                  <div className="text-gray-200 leading-relaxed whitespace-pre-wrap">
                    {campaignNarrative}
                  </div>
                </div>
                
                {/* Host Controls */}
                {isHost && (
                  <div className="mt-8 pt-6 border-t border-gray-700">
                    <div className="flex items-center justify-between">
                      <p className="text-gray-400 text-sm">
                        Game is active. Players can rejoin anytime before it expires.
                      </p>
                      <button
                        onClick={handleEndGame}
                        disabled={isEndingGame}
                        className="bg-red-600 hover:bg-red-700 disabled:bg-gray-600 text-white font-bold py-2 px-6 rounded-lg transition-colors"
                      >
                        {isEndingGame ? "Ending..." : "End Game"}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Sidebar */}
          <div className="lg:col-span-1">
            <PlayerList
              players={players}
              hostId={hostId}
              currentPlayerId={playerId}
              availableCharacters={availableCharacters}
              characterSelections={characterSelections}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
