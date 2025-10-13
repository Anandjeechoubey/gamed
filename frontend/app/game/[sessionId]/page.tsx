"use client";

import { useEffect, useState, use } from "react";
import { useRouter } from "next/navigation";
import { api, getApiUrl } from "@/lib/api";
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
import { NarrationPlayer } from "@/components/NarrationPlayer";
import DebugPanel from "@/components/DebugPanel";
import Toast from "@/components/Toast";
import IntroSceneView from "@/components/IntroSceneView";
import TransitionSceneView from "@/components/TransitionSceneView";
import WaitingRoomView from "@/components/WaitingRoomView";
import { Copy, Check, Loader2, Play } from "lucide-react";

interface PageProps {
  params: Promise<{ sessionId: string }>;
}

interface Character {
  id: string;
  name: string;
  description: string;
  attributes?: Record<string, unknown>;
  backstory?: string;
}

interface Scene {
  scene_id: string;
  scene_number: number;
  title: string;
  description: string;
  objective?: {
    description: string;
    completed: boolean;
  };
  actions?: SceneAction[];
  current_turn_player?: string;
}

interface SceneAction {
  action_id: string;
  player_name: string;
  action_text: string;
  narration: string;
  stat_changes?: {
    health_change?: number;
    items_gained?: string[];
    [key: string]: unknown;
  };
}

interface ExtendedPlayer extends Player {
  character?: Character;
  stats?: {
    health: number;
    max_health: number;
    level: number;
    experience: number;
    inventory: string[];
    status_effects?: string[];
  };
}

export default function GamePage({ params }: PageProps) {
  const resolvedParams = use(params);
  const sessionId = resolvedParams.sessionId;
  const router = useRouter();

  const [playerId, setPlayerId] = useState<string>("");
  const [, setPlayerName] = useState<string>("");
  const [userHandle, setUserHandle] = useState<string>("");
  const [players, setPlayers] = useState<ExtendedPlayer[]>([]);
  const [hostId, setHostId] = useState<string>("");
  const [gameStatus, setGameStatus] = useState<"waiting" | "world_generated" | "character_selection" | "ready" | "active" | "completed" | "campaign_completed">("waiting");
  const [, setCurrentTurn] = useState<GameTurn | null>(null);
  const [connected, setConnected] = useState(false);
  const [copied, setCopied] = useState(false);
  const [showToast, setShowToast] = useState(false);
  const [, setSubmittedCount] = useState(0);
  const [, setHasSubmitted] = useState(false);
  const [, setWs] = useState<WebSocketClient | null>(null);
  const [worldInput, setWorldInput] = useState("");
  const [availableCharacters, setAvailableCharacters] = useState<Character[]>([]);
  const [selectedCharacter, setSelectedCharacter] = useState<string | null>(null);
  const [isGeneratingWorld, setIsGeneratingWorld] = useState(false);
  const [characterSelections, setCharacterSelections] = useState<Record<string, string>>({});  // playerId -> characterId
  const [, setCampaignNarrative] = useState<string | null>(null);
  const [isLockingSelections, setIsLockingSelections] = useState(false);
  const [characterAvatars, setCharacterAvatars] = useState<Record<string, string>>({});  // characterId -> avatar URL
  const [sceneBackground, setSceneBackground] = useState<string | null>(null);  // Scene background image URL
  const [isEndingGame, setIsEndingGame] = useState(false);
  const [isStartingCampaign, setIsStartingCampaign] = useState(false);
  
  // Scene-based gameplay
  const [currentScene, setCurrentScene] = useState<Scene | null>(null);
  const [actionInput, setActionInput] = useState("");
  const [isSubmittingAction, setIsSubmittingAction] = useState(false);

  // Character intro & async gameplay
  const [introScene, setIntroScene] = useState<Scene | null>(null);
  const [transitionScene, setTransitionScene] = useState<Scene | null>(null);
  const [waitingRoom, setWaitingRoom] = useState<{
    waitingFor: string[];
    transitionScene?: Scene;
    nextEventName: string;
  } | null>(null);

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
        setPlayers(session.players as ExtendedPlayer[]);
        setHostId(session.host_id);
        setGameStatus(session.status as "waiting" | "world_generated" | "character_selection" | "ready" | "active" | "completed");
        
        // Restore available characters if they exist
        if (session.available_characters && session.available_characters.length > 0) {
          setAvailableCharacters(session.available_characters);
        }
        
        // Restore campaign narrative if it exists (old system - shouldn't be shown)
        if (session.campaign) {
          setCampaignNarrative(session.campaign);
        }
        
        // Restore current scene if it exists (NEW!)
        if (session.current_scene) {
          setCurrentScene(session.current_scene);
          console.log("Scene restored:", session.current_scene);
        }
        
        // Restore character selections from players
        const selections: Record<string, string> = {};
        session.players.forEach((player) => {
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
          hasScene: !!session.current_scene,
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
          const newPlayers = [...prev, message.player as ExtendedPlayer];
          console.log("Updated players list:", newPlayers);
          return newPlayers;
        });
        break;

      case "player_disconnected":
        setPlayers((prev) =>
          prev.filter((p) => p.id !== message.player_id)
        );
        break;

      case "player_reconnected":
        console.log("Player reconnected:", message.player_name);
        // Player is already in the list, just log the reconnection
        // Could add a toast notification here if desired
        break;

      case "game_started":
        setGameStatus("active");
        setCurrentTurn(message.turn as GameTurn);
        setHasSubmitted(false);
        setSubmittedCount(0);
        break;

      case "player_submitted":
        setSubmittedCount(message.submitted_count as number);
        if (message.player_id === playerId) {
          setHasSubmitted(true);
        }
        break;

      case "next_turn":
        setCurrentTurn(message.turn as GameTurn);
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
        setAvailableCharacters((message.characters || []) as Character[]);
        setGameStatus("character_selection");
        break;

      case "character_selected":
        console.log("Character selected:", message);
        const characterData = message.character as { id: string };
        setCharacterSelections(prev => ({
          ...prev,
          [message.player_id as string]: characterData.id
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
        console.log("Campaign started - should not see this anymore");
        setGameStatus("active");
        break;

      case "scene_started":
        console.log("Scene started", message);
        setGameStatus("active");
        setCurrentScene(message.scene as Scene);
        break;

      case "action_result":
        console.log("Action result received:", message);
        // Update scene with new action and narration
        setCurrentScene((prev) => {
          if (!prev) return prev;
          
          const updatedScene: Scene = {
            ...prev,
            actions: [...(prev.actions || []), message.action as SceneAction],
            current_turn_player: message.next_turn_player as string
          };
          
          // Update objective if scene is complete
          if (message.scene_complete && prev.objective) {
            updatedScene.objective = { 
              description: prev.objective.description,
              completed: true 
            };
          }
          
          console.log("Scene updated with new action:", updatedScene);
          return updatedScene;
        });
        
        // Update player stats if included
        if (message.updated_player_stats) {
          const statsData = message.updated_player_stats as ExtendedPlayer['stats'];
          setPlayers((prevPlayers) => 
            prevPlayers.map(p => 
              p.id === (message.updated_player_stats as { player_id: string }).player_id 
                ? { ...p, stats: statsData }
                : p
            )
          );
        }
        break;

      case "character_avatar_generated":
        console.log("Character avatar generated:", message.character_name);
        setCharacterAvatars(prev => ({
          ...prev,
          [message.character_id as string]: message.avatar as string
        }));
        break;

      case "scene_background_generated":
        console.log("Scene background generated");
        setSceneBackground(message.background as string);
        break;

      case "game_completed":
        console.log("Game completed", message);
        setGameStatus("completed");
        alert(message.message || "Game has been completed by the host");
        router.push("/dashboard");
        break;

      case "campaign_completed":
        console.log("Campaign completed", message);
        setGameStatus("campaign_completed");
        break;

      case "intro_scene":
        console.log("Intro scene received", message);
        // Game is already active, just show the intro scene overlay
        setIntroScene(message.scene as Scene);
        break;

      case "waiting_room":
        console.log("Waiting room", message);
        setWaitingRoom({
          waitingFor: message.waiting_for as string[],
          transitionScene: message.transition_scene as Scene | undefined,
          nextEventName: message.next_event_name as string
        });
        break;

      case "sync_scene_start":
        console.log("Sync scene started", message);
        setWaitingRoom(null);
        setTransitionScene(null);
        setCurrentScene(message.scene as Scene);
        setGameStatus("active");
        break;

      case "async_scene":
        console.log("Async scene started", message);
        setTransitionScene(null);
        setCurrentScene(message.scene as Scene);
        setGameStatus("active");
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
      await fetch(`${getApiUrl()}/api/sessions/${sessionId}/world`, {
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
      await fetch(`${getApiUrl()}/api/sessions/${sessionId}/select_character`, {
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
      await fetch(`${getApiUrl()}/api/sessions/${sessionId}/lock_selections`, {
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
    setIsStartingCampaign(true);
    try {
      await api.startGame(sessionId);
      console.log("Campaign generation started");
    } catch (error) {
      console.error("Failed to start campaign:", error);
      alert("Failed to start campaign. Please try again.");
    } finally {
      setIsStartingCampaign(false);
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

  const handleSubmitAction = async () => {
    if (!actionInput.trim()) {
      alert("Please enter an action");
      return;
    }

    setIsSubmittingAction(true);
    try {
      await fetch(`${getApiUrl()}/api/sessions/${sessionId}/action`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          player_id: playerId,
          action_text: actionInput
        })
      });
      setActionInput(""); // Clear input after submission
    } catch (error) {
      console.error("Failed to submit action:", error);
      alert("Failed to submit action. Please try again.");
    } finally {
      setIsSubmittingAction(false);
    }
  };

  const handleContinueIntro = async () => {
    // Call progress endpoint to move from intro to transition/main event
    try {
      await fetch(`${getApiUrl()}/api/sessions/${sessionId}/player/${playerId}/progress`, {
        method: "POST"
      });
      setIntroScene(null); // Clear intro scene, transition will be sent via WebSocket
    } catch (error) {
      console.error("Failed to progress from intro:", error);
      alert("Failed to continue. Please try again.");
    }
  };

  const handleTransitionReady = async () => {
    // Just clear transition scene, player is ready for next event
    setTransitionScene(null);
    // The next scene will be delivered via WebSocket
  };

  const handleNextScene = async () => {
    try {
      await fetch(`${getApiUrl()}/api/sessions/${sessionId}/next_scene`, {
        method: "POST"
      });
    } catch (error) {
      console.error("Failed to generate next scene:", error);
      alert("Failed to generate next scene.");
    }
  };

  const copySessionCode = async () => {
    try {
      await navigator.clipboard.writeText(sessionId);
      setCopied(true);
      setShowToast(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error("Failed to copy session code:", error);
      // Still show toast but with error type
      setShowToast(true);
    }
  };

  const isHost = playerId === hostId;
  
  // Get current player's character name
  const currentPlayer = players.find(p => p.id === playerId);
  const characterName = currentPlayer?.character?.name || "Your Character";

  return (
    <div 
      className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-4 transition-all duration-1000"
      style={sceneBackground ? {
        backgroundImage: `linear-gradient(rgba(0, 0, 0, 0.6), rgba(0, 0, 0, 0.6)), url(${sceneBackground})`,
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        backgroundAttachment: 'fixed'
      } : undefined}
    >
      {/* Character Intro Scene Overlay */}
      {introScene && (
        <IntroSceneView
          scene={introScene}
          characterName={characterName}
          onContinue={handleContinueIntro}
        />
      )}

      {/* Transition Scene Overlay */}
      {transitionScene && !waitingRoom && (
        <TransitionSceneView
          scene={transitionScene}
          onReady={handleTransitionReady}
        />
      )}

      {/* Waiting Room Overlay */}
      {waitingRoom && (
        <WaitingRoomView
          waitingFor={waitingRoom.waitingFor}
          transitionScene={waitingRoom.transitionScene}
          nextEventName={waitingRoom.nextEventName}
        />
      )}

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
                            <strong>Class:</strong> {(character.attributes?.class as string) || "Unknown"}
                          </p>
                          <p className="text-blue-400">
                            <strong>Specialty:</strong> {(character.attributes?.specialty as string) || "Unknown"}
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
                    disabled={isStartingCampaign}
                    className="bg-purple-600 hover:bg-purple-700 disabled:bg-purple-800 disabled:cursor-not-allowed text-white font-bold py-3 px-8 rounded-lg transition-colors flex items-center justify-center gap-2 mx-auto"
                  >
                    {isStartingCampaign ? (
                      <>
                        <Loader2 className="w-5 h-5 animate-spin" />
                        Starting Campaign...
                      </>
                    ) : (
                      <>
                        <Play className="w-5 h-5" />
                        Start Campaign
                      </>
                    )}
                  </button>
                )}
                {!isHost && (
                  <p className="text-yellow-400">
                    Waiting for host to start the campaign...
                  </p>
                )}
              </div>
            )}

            {gameStatus === "active" && currentScene && (
              <div className="space-y-6">
                {/* Scene Header */}
                <div className="bg-gradient-to-r from-purple-900 to-blue-900 rounded-lg p-6 shadow-lg">
                  <div className="flex items-center justify-between mb-2">
                    <h2 className="text-3xl font-bold text-white">
                      Scene {currentScene.scene_number}: {currentScene.title}
                    </h2>
                    {isHost && (
                      <button
                        onClick={handleEndGame}
                        disabled={isEndingGame}
                        className="bg-red-600 hover:bg-red-700 disabled:bg-gray-600 text-white font-bold py-2 px-4 rounded-lg transition-colors text-sm"
                      >
                        {isEndingGame ? "Ending..." : "End Game"}
                      </button>
                    )}
                  </div>
                  <div className="bg-black/20 rounded p-4 mt-4">
                    <p className="text-sm text-purple-300 font-semibold mb-2">🎯 Objective:</p>
                    <p className="text-white">{currentScene.objective?.description}</p>
                    {currentScene.objective?.completed && (
                      <p className="text-green-400 font-bold mt-2">✅ Objective Complete!</p>
                    )}
                  </div>
                </div>

                {/* Scene Description */}
                <div className="bg-gray-800 rounded-lg p-8 shadow-lg">
                  {/* TTS Narration Player */}
                  <div className="mb-4 flex justify-end">
                    <NarrationPlayer 
                      text={currentScene.description}
                      autoPlay={true}
                    />
                  </div>
                  
                  <div className="prose prose-invert max-w-none">
                    <div className="text-gray-200 leading-relaxed whitespace-pre-wrap text-lg">
                      {currentScene.description}
                    </div>
                  </div>
                </div>

                {/* Action History */}
                {currentScene.actions && currentScene.actions.length > 0 && (
                  <div className="bg-gray-800 rounded-lg p-6 shadow-lg space-y-4">
                    <h3 className="text-xl font-bold text-white mb-4">📜 Story So Far</h3>
                    {currentScene.actions.map((action: any) => (
                      <div key={action.action_id} className="border-l-4 border-blue-500 pl-4 py-2 bg-gray-900/30 rounded-r-lg">
                        <div className="flex items-start justify-between mb-2">
                          <p className="text-blue-400 font-semibold">
                          {action.player_name}: &quot;{action.action_text}&quot;
                          </p>
                        </div>
                        
                        <div className="text-gray-300 mt-2 italic bg-black/20 rounded p-3">
                          {action.narration}
                        </div>
                        
                        {/* TTS Player for action narration */}
                        <div className="mt-2 flex justify-end">
                          <NarrationPlayer 
                            text={action.narration}
                            autoPlay={false}
                          />
                        </div>
                        
                        {action.stat_changes && (action.stat_changes.items_gained?.length > 0 || action.stat_changes.health_change !== 0) && (
                          <div className="text-sm text-yellow-400 mt-2">
                            {(action.stat_changes.health_change ?? 0) !== 0 && (
                              <span className="mr-4">
                                {(action.stat_changes.health_change ?? 0) > 0 ? '❤️ +' : '💔 '}
                                {action.stat_changes.health_change ?? 0} HP
                              </span>
                            )}
                            {action.stat_changes.items_gained && Array.isArray(action.stat_changes.items_gained) && action.stat_changes.items_gained.map((item: string) => (
                              <span key={item} className="mr-2">🎒 +{item}</span>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {/* Action Input */}
                {!currentScene.objective?.completed && (
                  <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
                    <div className="mb-4">
                      {currentScene.current_turn_player === playerId ? (
                        <p className="text-green-400 font-bold text-lg">🎮 It&apos;s your turn!</p>
                      ) : (
                        <p className="text-yellow-400 font-semibold">
                          ⏳ Waiting for {players.find(p => p.id === currentScene.current_turn_player)?.name || "another player"}&apos;s action...
                        </p>
                      )}
                    </div>
                    
                    <div className="space-y-3">
                      <textarea
                        value={actionInput}
                        onChange={(e) => setActionInput(e.target.value)}
                        placeholder="What do you do? (e.g., 'I search the room for clues', 'I attack the goblin', 'I try to persuade the guard')"
                        className="w-full bg-gray-700 text-white rounded-lg p-4 min-h-[100px] resize-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
                        disabled={currentScene.current_turn_player !== playerId || isSubmittingAction}
                        onKeyPress={(e) => {
                          if (e.key === 'Enter' && !e.shiftKey) {
                            e.preventDefault();
                            if (currentScene.current_turn_player === playerId) {
                              handleSubmitAction();
                            }
                          }
                        }}
                      />
                      <button
                        onClick={handleSubmitAction}
                        disabled={currentScene.current_turn_player !== playerId || isSubmittingAction || !actionInput.trim()}
                        className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-bold py-3 px-6 rounded-lg transition-colors"
                      >
                        {isSubmittingAction ? "Submitting..." : "Take Action"}
                      </button>
                    </div>
                  </div>
                )}

                {/* Next Scene Button (Host only, when objective complete) */}
                {isHost && currentScene.objective?.completed && (
                  <div className="bg-green-900/30 border-2 border-green-500 rounded-lg p-6 shadow-lg text-center">
                    <p className="text-green-400 font-bold mb-4">
                      ✅ Scene Complete! Ready for the next chapter?
                    </p>
                    <button
                      onClick={handleNextScene}
                      className="bg-green-600 hover:bg-green-700 text-white font-bold py-3 px-8 rounded-lg transition-colors"
                    >
                      Continue to Next Scene
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* Campaign Completed View */}
            {gameStatus === "campaign_completed" && (
              <div className="bg-gradient-to-br from-purple-900 via-blue-900 to-purple-800 rounded-lg p-8 shadow-2xl text-center">
                <div className="mb-6">
                  <div className="inline-block p-4 bg-yellow-500/20 rounded-full mb-4">
                    <svg className="w-16 h-16 text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
                    </svg>
                  </div>
                  <h2 className="text-4xl font-bold text-white mb-4">
                    🎉 Campaign Complete! 🎉
                  </h2>
                  <p className="text-xl text-gray-200 mb-6">
                    Congratulations! Your epic adventure has reached its conclusion.
                  </p>
                </div>

                {/* Scene Background */}
                {sceneBackground && (
                  <div className="mb-6 rounded-lg overflow-hidden border-4 border-purple-500">
                    <img 
                      src={sceneBackground} 
                      alt="Final Scene" 
                      className="w-full h-64 object-cover"
                    />
                  </div>
                )}

                {/* Final Scene Info */}
                {currentScene && (
                  <div className="bg-black/30 rounded-lg p-6 mb-6 text-left">
                    <h3 className="text-2xl font-bold text-purple-300 mb-3">
                      Final Scene: {currentScene.title}
                    </h3>
                    <p className="text-gray-300 leading-relaxed">
                      {currentScene.description}
                    </p>
                  </div>
                )}

                {/* Party Members */}
                <div className="bg-black/30 rounded-lg p-6 mb-6">
                  <h3 className="text-xl font-bold text-white mb-4">Party Members</h3>
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                    {players.map((player) => {
                      const character = player.character;
                      return (
                        <div key={player.id} className="bg-gray-800/50 rounded-lg p-4 text-center">
                          {character && characterAvatars[character.id] && (
                            <img 
                              src={characterAvatars[character.id]} 
                              alt={character.name}
                              className="w-16 h-16 rounded-full mx-auto mb-2 border-2 border-purple-500"
                            />
                          )}
                          <p className="text-white font-bold">{player.name}</p>
                          {character && (
                            <p className="text-purple-300 text-sm">{character.name}</p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex gap-4 justify-center">
                  <button
                    onClick={() => router.push("/dashboard")}
                    className="bg-purple-600 hover:bg-purple-700 text-white font-bold py-3 px-8 rounded-lg transition-colors flex items-center gap-2"
                  >
                    Return to Dashboard
                  </button>
                  {isHost && (
                    <button
                      onClick={handleEndGame}
                      disabled={isEndingGame}
                      className="bg-gray-600 hover:bg-gray-700 disabled:bg-gray-800 text-white font-bold py-3 px-8 rounded-lg transition-colors"
                    >
                      {isEndingGame ? "Ending..." : "End Game Session"}
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Sidebar */}
          <div className="lg:col-span-1 space-y-4">
            {/* Player Stats (Active Game) */}
            {gameStatus === "active" && players.length > 0 && (
              <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
                <h3 className="text-xl font-bold text-white mb-4">🎭 Party</h3>
                <div className="space-y-4">
                  {players.map((player: ExtendedPlayer) => (
                    <div 
                      key={player.id} 
                      className={`bg-gray-700 rounded-lg p-4 border-2 ${
                        player.id === playerId 
                          ? 'border-blue-500' 
                          : currentScene?.current_turn_player === player.id
                          ? 'border-yellow-500'
                          : 'border-transparent'
                      }`}
                    >
                      {/* Player Name & Character */}
                      <div className="flex items-center justify-between mb-3">
                        <div>
                          <p className="text-white font-bold">{player.name}</p>
                          <p className="text-gray-400 text-sm">
                            {player.character?.name || "No character"}
                          </p>
                        </div>
                        {currentScene?.current_turn_player === player.id && (
                          <span className="text-yellow-400 text-xs font-bold animate-pulse">
                            🎮 TURN
                          </span>
                        )}
                      </div>

                      {/* Stats */}
                      {player.stats && (
                        <div className="space-y-2">
                          {/* Health Bar */}
                          <div>
                            <div className="flex justify-between text-xs mb-1">
                              <span className="text-gray-400">HP</span>
                              <span className="text-red-400 font-mono">
                                {player.stats.health}/{player.stats.max_health}
                              </span>
                            </div>
                            <div className="w-full bg-gray-600 rounded-full h-2">
                              <div 
                                className="bg-gradient-to-r from-red-600 to-red-400 h-2 rounded-full transition-all duration-300"
                                style={{ width: `${(player.stats.health / player.stats.max_health) * 100}%` }}
                              />
                            </div>
                          </div>

                          {/* Level & XP */}
                          <div className="flex items-center justify-between text-sm">
                            <div className="flex items-center gap-2">
                              <span className="text-purple-400 font-bold">
                                Lvl {player.stats.level}
                              </span>
                              <span className="text-gray-500">|</span>
                              <span className="text-blue-400 text-xs">
                                {player.stats.experience} XP
                              </span>
                            </div>
                          </div>

                          {/* Inventory */}
                          {player.stats.inventory && player.stats.inventory.length > 0 && (
                            <div className="mt-2 pt-2 border-t border-gray-600">
                              <p className="text-xs text-gray-400 mb-1">🎒 Inventory:</p>
                              <div className="flex flex-wrap gap-1">
                                {player.stats.inventory.slice(0, 5).map((item: string, idx) => (
                                  <span 
                                    key={idx} 
                                    className="text-xs bg-gray-600 text-yellow-300 px-2 py-1 rounded"
                                    title={item}
                                  >
                                    {item.length > 10 ? item.substring(0, 10) + '...' : item}
                                  </span>
                                ))}
                                {player.stats.inventory.length > 5 && (
                                  <span className="text-xs text-gray-400">
                                    +{player.stats.inventory.length - 5} more
                                  </span>
                                )}
                              </div>
                            </div>
                          )}

                          {/* Status Effects */}
                          {player.stats.status_effects && player.stats.status_effects.length > 0 && (
                            <div className="mt-2 pt-2 border-t border-gray-600">
                              <p className="text-xs text-gray-400 mb-1">✨ Effects:</p>
                              <div className="flex flex-wrap gap-1">
                                {player.stats.status_effects.map((effect: string, idx) => (
                                  <span 
                                    key={idx} 
                                    className="text-xs bg-purple-900/50 text-purple-300 px-2 py-1 rounded"
                                  >
                                    {effect}
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Player List (Non-Active Game) */}
            {gameStatus !== "active" && gameStatus !== "campaign_completed" && (
              <PlayerList
                players={players}
                hostId={hostId}
                currentPlayerId={playerId}
                availableCharacters={availableCharacters}
                characterSelections={characterSelections}
                characterAvatars={characterAvatars}
              />
            )}
          </div>
        </div>
      </div>

      {/* Debug Panel - Always Available */}
      <DebugPanel sessionId={sessionId} />

      {/* Toast Notification */}
      {showToast && (
        <Toast
          message="Session code copied to clipboard!"
          type="success"
          duration={3000}
          onClose={() => setShowToast(false)}
        />
      )}
    </div>
  );
}
