"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Sword, Users, Loader2 } from "lucide-react";

export default function Home() {
  const router = useRouter();
  const [mode, setMode] = useState<"menu" | "create" | "join">("menu");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Create session form
  const [hostName, setHostName] = useState("");
  const [maxPlayers, setMaxPlayers] = useState(6);

  // Join session form
  const [sessionId, setSessionId] = useState("");
  const [playerName, setPlayerName] = useState("");

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault();
    console.log("Creating session...", { hostName, maxPlayers });
    setLoading(true);
    setError("");

    try {
      const response = await api.createSession({
        host_name: hostName,
        max_players: maxPlayers,
      });

      console.log("Session created:", response);

      // Store session info in localStorage
      localStorage.setItem("sessionId", response.session_id);
      localStorage.setItem("playerId", response.host_id);
      localStorage.setItem("playerName", hostName);

      // Navigate to game page
      console.log("Navigating to game page...");
      router.push(`/game/${response.session_id}`);
    } catch (err) {
      console.error("Failed to create session:", err);
      setError("Failed to create session. Please try again.");
      setLoading(false);
    }
  };

  const handleJoinSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await api.joinSession({
        session_id: sessionId,
        player_name: playerName,
      });

      // Store session info in localStorage
      localStorage.setItem("sessionId", response.session_id);
      localStorage.setItem("playerId", response.player_id);
      localStorage.setItem("playerName", response.player_name);

      // Navigate to game page
      router.push(`/game/${response.session_id}`);
    } catch (err) {
      setError("Failed to join session. Please check the session code.");
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 flex items-center justify-center p-4">
      <div className="max-w-md w-full">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-4">
            <Sword className="w-12 h-12 text-purple-400" />
            <h1 className="text-5xl font-bold text-white">D&D AI</h1>
          </div>
          <p className="text-gray-300 text-lg">
            AI-Powered Multiplayer Adventure
          </p>
        </div>

        {/* Menu */}
        {mode === "menu" && (
          <div className="bg-gray-800 rounded-lg p-8 shadow-2xl space-y-4">
            <button
              onClick={() => setMode("create")}
              className="w-full bg-purple-600 hover:bg-purple-700 text-white font-bold py-4 px-6 rounded-lg transition-colors flex items-center justify-center gap-3"
            >
              <Sword className="w-5 h-5" />
              Create New Adventure
            </button>
            <button
              onClick={() => setMode("join")}
              className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-4 px-6 rounded-lg transition-colors flex items-center justify-center gap-3"
            >
              <Users className="w-5 h-5" />
              Join Existing Game
            </button>
          </div>
        )}

        {/* Create Session Form */}
        {mode === "create" && (
          <div className="bg-gray-800 rounded-lg p-8 shadow-2xl">
            <h2 className="text-2xl font-bold text-white mb-6">
              Create Adventure
            </h2>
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
                  Max Players (2-6)
                </label>
                <input
                  type="number"
                  value={maxPlayers}
                  onChange={(e) => setMaxPlayers(Number(e.target.value))}
                  min={2}
                  max={6}
                  required
                  className="w-full px-4 py-3 bg-gray-700 text-white rounded-lg border-2 border-gray-600 focus:border-purple-500 focus:outline-none"
                />
              </div>
              {error && <p className="text-red-400 text-sm">{error}</p>}
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setMode("menu")}
                  className="flex-1 bg-gray-700 hover:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors"
                  disabled={loading}
                >
                  Back
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="flex-1 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Creating...
                    </>
                  ) : (
                    "Create"
                  )}
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Join Session Form */}
        {mode === "join" && (
          <div className="bg-gray-800 rounded-lg p-8 shadow-2xl">
            <h2 className="text-2xl font-bold text-white mb-6">Join Game</h2>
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
              {error && <p className="text-red-400 text-sm">{error}</p>}
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setMode("menu")}
                  className="flex-1 bg-gray-700 hover:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors"
                  disabled={loading}
                >
                  Back
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  {loading ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Joining...
                    </>
                  ) : (
                    "Join"
                  )}
                </button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
