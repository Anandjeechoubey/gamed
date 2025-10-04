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
  const [players, setPlayers] = useState<Player[]>([]);
  const [hostId, setHostId] = useState<string>("");
  const [gameStatus, setGameStatus] = useState<"waiting" | "active" | "completed">("waiting");
  const [currentTurn, setCurrentTurn] = useState<GameTurn | null>(null);
  const [connected, setConnected] = useState(false);
  const [copied, setCopied] = useState(false);
  const [submittedCount, setSubmittedCount] = useState(0);
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const [ws, setWs] = useState<WebSocketClient | null>(null);

  useEffect(() => {
    // Get player info from localStorage
    const storedPlayerId = localStorage.getItem("playerId");
    const storedPlayerName = localStorage.getItem("playerName");
    const storedSessionId = localStorage.getItem("sessionId");

    if (!storedPlayerId || !storedPlayerName || storedSessionId !== sessionId) {
      router.push("/");
      return;
    }

    setPlayerId(storedPlayerId);
    setPlayerName(storedPlayerName);

    // Fetch session details
    fetchSessionDetails();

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
      websocket.disconnect();
    };
  }, [sessionId, router]);

  const fetchSessionDetails = async () => {
    try {
      const session = await api.getSession(sessionId);
      setPlayers(session.players);
      setHostId(session.host_id);
      setGameStatus(session.status as "waiting" | "active" | "completed");
    } catch (error) {
      console.error("Failed to fetch session:", error);
    }
  };

  const handleWebSocketMessage = (message: WSMessage) => {
    console.log("WebSocket message:", message);

    switch (message.type) {
      case "player_joined":
        setPlayers((prev) => [...prev, message.player]);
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
    }
  };

  const handleStartGame = async () => {
    try {
      await api.startGame(sessionId);
    } catch (error) {
      console.error("Failed to start game:", error);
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
              <div className="bg-gray-800 rounded-lg p-8 text-center shadow-lg">
                <h2 className="text-2xl font-bold text-white mb-4">
                  Waiting for Players...
                </h2>
                <p className="text-gray-300 mb-6">
                  Share the session code with your friends to join the adventure!
                </p>
                {isHost && (
                  <button
                    onClick={handleStartGame}
                    disabled={players.length < 2}
                    className="bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-bold py-3 px-8 rounded-lg transition-colors flex items-center justify-center gap-2 mx-auto"
                  >
                    <Play className="w-5 h-5" />
                    Start Adventure
                    {players.length < 2 && (
                      <span className="text-sm">(Need 2+ players)</span>
                    )}
                  </button>
                )}
                {!isHost && (
                  <p className="text-yellow-400">
                    Waiting for host to start the game...
                  </p>
                )}
              </div>
            )}

            {gameStatus === "active" && currentTurn && (
              <>
                <NarrationDisplay
                  narration={currentTurn.narration}
                  turnNumber={currentTurn.turn_number}
                />

                {hasSubmitted ? (
                  <div className="bg-gray-800 rounded-lg p-8 text-center shadow-lg">
                    <Loader2 className="w-12 h-12 text-purple-400 animate-spin mx-auto mb-4" />
                    <h3 className="text-xl font-bold text-white mb-2">
                      Response Submitted!
                    </h3>
                    <p className="text-gray-300">
                      Waiting for other players... ({submittedCount}/{players.length})
                    </p>
                  </div>
                ) : (
                  <PromptInput
                    prompt={currentTurn.prompt}
                    onSubmit={handleSubmitResponse}
                    disabled={hasSubmitted}
                  />
                )}
              </>
            )}
          </div>

          {/* Sidebar */}
          <div className="lg:col-span-1">
            <PlayerList
              players={players}
              hostId={hostId}
              currentPlayerId={playerId}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
