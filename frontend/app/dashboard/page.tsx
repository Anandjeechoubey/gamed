"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { GameHistory } from "@/lib/types";
import { Sword, Users, Plus, History, LogOut, Clock, User } from "lucide-react";

export default function DashboardPage() {
  const router = useRouter();
  const [userHandle, setUserHandle] = useState<string>("");
  const [displayName, setDisplayName] = useState<string>("");
  const [games, setGames] = useState<GameHistory[]>([]);
  const [activeGames, setActiveGames] = useState<GameHistory[]>([]);
  const [loading, setLoading] = useState(true);
  const [mode, setMode] = useState<"menu" | "create" | "join">("menu");

  // Create session form
  const [hostName, setHostName] = useState("");
  const [maxPlayers, setMaxPlayers] = useState(6);

  // Join session form
  const [sessionId, setSessionId] = useState("");
  const [playerName, setPlayerName] = useState("");

  useEffect(() => {
    const handle = localStorage.getItem("userHandle");
    const name = localStorage.getItem("userDisplayName");

    if (!handle || !name) {
      router.push("/auth");
      return;
    }

    setUserHandle(handle);
    setDisplayName(name);
    setHostName(name);
    setPlayerName(name);

    // Fetch user's games
    loadGames(handle);
  }, [router]);

  const loadGames = async (handle: string) => {
    try {
      const [userGames, activeUserGames] = await Promise.all([
        api.getUserGames(handle),
        api.getActiveGames(handle)
      ]);
      setGames(userGames);
      setActiveGames(activeUserGames);
    } catch (error) {
      console.error("Failed to load games:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("userHandle");
    localStorage.removeItem("userDisplayName");
    router.push("/auth");
  };

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      const response = await api.createSession({
        host_name: hostName,
        user_handle: userHandle,
        max_players: maxPlayers,
      });

      // Store session info in localStorage
      localStorage.setItem("sessionId", response.session_id);
      localStorage.setItem("playerId", response.host_id);
      localStorage.setItem("playerName", hostName);

      // Navigate to game page
      router.push(`/game/${response.session_id}`);
    } catch (err) {
      console.error("Failed to create session:", err);
      alert("Failed to create session. Please try again.");
      setLoading(false);
    }
  };

  const handleJoinSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      const response = await api.joinSession({
        session_id: sessionId,
        player_name: playerName,
        user_handle: userHandle,
      });

      // Store session info in localStorage
      localStorage.setItem("sessionId", response.session_id);
      localStorage.setItem("playerId", response.player_id);
      localStorage.setItem("playerName", response.player_name);

      // Navigate to game page
      router.push(`/game/${response.session_id}`);
    } catch (err) {
      alert("Failed to join session. Please check the session code.");
      setLoading(false);
    }
  };

  const viewGameHistory = (sessionId: string) => {
    router.push(`/history/${sessionId}`);
  };

  const handleResumeGame = async (sessionId: string) => {
    setLoading(true);
    try {
      const response = await api.resumeGame(sessionId, {
        session_id: sessionId,
        player_name: playerName,
        user_handle: userHandle,
      });

      // Store session info in localStorage
      localStorage.setItem("sessionId", response.session_id);
      localStorage.setItem("playerId", response.player_id);
      localStorage.setItem("playerName", response.player_name);

      // Navigate to game page
      router.push(`/game/${response.session_id}`);
    } catch (err: any) {
      alert(err.message || "Failed to resume game. It may have expired.");
      setLoading(false);
      // Reload games to update status
      loadGames(userHandle);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  if (loading && !userHandle) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 flex items-center justify-center">
        <div className="text-white text-xl">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-4">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="bg-gray-800 rounded-lg p-6 mb-6 shadow-lg">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Sword className="w-10 h-10 text-purple-400" />
              <div>
                <h1 className="text-3xl font-bold text-white">Dashboard</h1>
                <p className="text-gray-300 flex items-center gap-2 mt-1">
                  <User className="w-4 h-4" />
                  {displayName} (@{userHandle})
                </p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="flex items-center gap-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors"
            >
              <LogOut className="w-4 h-4" />
              Logout
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Quick Actions */}
            {mode === "menu" && (
              <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
                <h2 className="text-2xl font-bold text-white mb-4">Quick Actions</h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <button
                    onClick={() => setMode("create")}
                    className="bg-purple-600 hover:bg-purple-700 text-white font-bold py-4 px-6 rounded-lg transition-colors flex items-center justify-center gap-3"
                  >
                    <Plus className="w-5 h-5" />
                    Create New Adventure
                  </button>
                  <button
                    onClick={() => setMode("join")}
                    className="bg-blue-600 hover:bg-blue-700 text-white font-bold py-4 px-6 rounded-lg transition-colors flex items-center justify-center gap-3"
                  >
                    <Users className="w-5 h-5" />
                    Join Existing Game
                  </button>
                </div>
              </div>
            )}

            {/* Create Form */}
            {mode === "create" && (
              <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
                <h2 className="text-2xl font-bold text-white mb-4">Create Adventure</h2>
                <form onSubmit={handleCreateSession} className="space-y-4">
                  <div>
                    <label className="block text-gray-300 font-medium mb-2">
                      Your Name
                    </label>
                    <input
                      type="text"
                      value={hostName}
                      onChange={(e) => setHostName(e.target.value)}
                      required
                      className="w-full px-4 py-3 bg-gray-700 text-white rounded-lg border-2 border-gray-600 focus:border-purple-500 focus:outline-none"
                      placeholder="Enter your name"
                    />
                  </div>
                  <div>
                    <label className="block text-gray-300 font-medium mb-2">
                      Max Players (1-6)
                    </label>
                    <input
                      type="number"
                      value={maxPlayers}
                      onChange={(e) => setMaxPlayers(Number(e.target.value))}
                      min={1}
                      max={6}
                      required
                      className="w-full px-4 py-3 bg-gray-700 text-white rounded-lg border-2 border-gray-600 focus:border-purple-500 focus:outline-none"
                    />
                  </div>
                  <div className="flex gap-3">
                    <button
                      type="button"
                      onClick={() => setMode("menu")}
                      className="flex-1 bg-gray-700 hover:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors"
                    >
                      Back
                    </button>
                    <button
                      type="submit"
                      disabled={loading}
                      className="flex-1 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors"
                    >
                      Create
                    </button>
                  </div>
                </form>
              </div>
            )}

            {/* Join Form */}
            {mode === "join" && (
              <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
                <h2 className="text-2xl font-bold text-white mb-4">Join Game</h2>
                <form onSubmit={handleJoinSession} className="space-y-4">
                  <div>
                    <label className="block text-gray-300 font-medium mb-2">
                      Session Code
                    </label>
                    <input
                      type="text"
                      value={sessionId}
                      onChange={(e) => setSessionId(e.target.value)}
                      required
                      className="w-full px-4 py-3 bg-gray-700 text-white rounded-lg border-2 border-gray-600 focus:border-blue-500 focus:outline-none"
                      placeholder="Enter session code"
                    />
                  </div>
                  <div>
                    <label className="block text-gray-300 font-medium mb-2">
                      Your Name
                    </label>
                    <input
                      type="text"
                      value={playerName}
                      onChange={(e) => setPlayerName(e.target.value)}
                      required
                      className="w-full px-4 py-3 bg-gray-700 text-white rounded-lg border-2 border-gray-600 focus:border-blue-500 focus:outline-none"
                      placeholder="Enter your name"
                    />
                  </div>
                  <div className="flex gap-3">
                    <button
                      type="button"
                      onClick={() => setMode("menu")}
                      className="flex-1 bg-gray-700 hover:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors"
                    >
                      Back
                    </button>
                    <button
                      type="submit"
                      disabled={loading}
                      className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors"
                    >
                      Join
                    </button>
                  </div>
                </form>
              </div>
            )}
          </div>

          {/* Game History Sidebar */}
          <div className="lg:col-span-1 space-y-6">
            {/* Active Games */}
            {activeGames.length > 0 && (
              <div className="bg-gray-800 rounded-lg p-6 shadow-lg border-2 border-green-500/30">
                <div className="flex items-center gap-2 mb-4">
                  <Sword className="w-5 h-5 text-green-400" />
                  <h2 className="text-xl font-bold text-white">Active Games</h2>
                </div>
                <div className="space-y-3">
                  {activeGames.map((game) => (
                    <div
                      key={game.id}
                      className="bg-gray-700 p-4 rounded-lg border-2 border-green-600/50"
                    >
                      <div className="flex items-start justify-between mb-2">
                        <div className="flex-1">
                          <p className="text-white font-medium">
                            Session: {game.session_id}
                          </p>
                          <p className="text-gray-400 text-sm flex items-center gap-1 mt-1">
                            <Clock className="w-3 h-3" />
                            {formatDate(game.created_at)}
                          </p>
                        </div>
                        <span className="px-2 py-1 rounded text-xs font-medium bg-green-900/30 text-green-400 animate-pulse">
                          Active
                        </span>
                      </div>
                      <div className="flex items-center gap-2 text-sm text-gray-400 mb-3">
                        <Users className="w-4 h-4" />
                        <span>{game.participant_count} player{game.participant_count !== 1 ? "s" : ""}</span>
                      </div>
                      <button
                        onClick={() => handleResumeGame(game.session_id)}
                        disabled={loading}
                        className="w-full bg-green-600 hover:bg-green-700 disabled:bg-gray-600 text-white font-bold py-2 px-4 rounded transition-colors"
                      >
                        Resume Game
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Game History */}
            <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
              <div className="flex items-center gap-2 mb-4">
                <History className="w-5 h-5 text-purple-400" />
                <h2 className="text-xl font-bold text-white">Game History</h2>
              </div>

              {games.length === 0 ? (
                <p className="text-gray-400 text-center py-8">
                  No games played yet. Start your first adventure!
                </p>
              ) : (
                <div className="space-y-3 max-h-[400px] overflow-y-auto">
                  {games.filter(g => g.status !== "active").map((game) => (
                    <div
                      key={game.id}
                      onClick={() => viewGameHistory(game.session_id)}
                      className="bg-gray-700 hover:bg-gray-600 p-4 rounded-lg cursor-pointer transition-colors"
                    >
                      <div className="flex items-start justify-between mb-2">
                        <div className="flex-1">
                          <p className="text-white font-medium">
                            Session: {game.session_id}
                          </p>
                          <p className="text-gray-400 text-sm flex items-center gap-1 mt-1">
                            <Clock className="w-3 h-3" />
                            {formatDate(game.created_at)}
                          </p>
                        </div>
                        <span
                          className={`px-2 py-1 rounded text-xs font-medium ${
                            game.status === "completed"
                              ? "bg-green-900/30 text-green-400"
                              : "bg-blue-900/30 text-blue-400"
                          }`}
                        >
                          {game.status}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 text-sm text-gray-400">
                        <Users className="w-4 h-4" />
                        <span>{game.participant_count} player{game.participant_count !== 1 ? "s" : ""}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
