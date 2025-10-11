"use client";

import { useEffect, useState, use } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { GameEvent } from "@/lib/types";
import { ArrowLeft, Users, Calendar, Scroll, Sparkles } from "lucide-react";

interface PageProps {
  params: Promise<{ sessionId: string }>;
}

interface GameHistoryData {
  session_id: string;
  host_handle: string;
  status: string;
  created_at: string;
  completed_at: string | null;
  participants: Participant[];
  campaign_content: string | null;
  events: GameEvent[];
}

interface Participant {
  user_handle: string;
  character_name: string | null;
}

export default function GameHistoryPage({ params }: PageProps) {
  const resolvedParams = use(params);
  const sessionId = resolvedParams.sessionId;
  const router = useRouter();

  const [loading, setLoading] = useState(true);
  const [gameData, setGameData] = useState<GameHistoryData | null>(null);
  const [events, setEvents] = useState<GameEvent[]>([]);

  useEffect(() => {
    const userHandle = localStorage.getItem("userHandle");
    if (!userHandle) {
      router.push("/auth");
      return;
    }

    loadGameHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, router]);

  const loadGameHistory = async () => {
    try {
      const data = await api.getGameHistory(sessionId);
      setGameData(data);
      setEvents(data.events || []);
    } catch (error) {
      console.error("Failed to load game history:", error);
      alert("Failed to load game history");
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const getEventIcon = (eventType: string) => {
    switch (eventType) {
      case "session_created":
      case "player_joined":
        return <Users className="w-5 h-5 text-blue-400" />;
      case "world_generated":
      case "world_generation_started":
        return <Sparkles className="w-5 h-5 text-purple-400" />;
      case "campaign_started":
      case "campaign_generated":
        return <Scroll className="w-5 h-5 text-green-400" />;
      default:
        return <Calendar className="w-5 h-5 text-gray-400" />;
    }
  };

  const getEventColor = (eventType: string) => {
    switch (eventType) {
      case "session_created":
      case "player_joined":
        return "border-blue-500 bg-blue-900/20";
      case "world_generated":
      case "world_generation_started":
      case "characters_generated":
        return "border-purple-500 bg-purple-900/20";
      case "character_selected":
        return "border-yellow-500 bg-yellow-900/20";
      case "selections_locked":
        return "border-orange-500 bg-orange-900/20";
      case "campaign_started":
      case "campaign_generated":
        return "border-green-500 bg-green-900/20";
      default:
        return "border-gray-500 bg-gray-900/20";
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 flex items-center justify-center">
        <div className="text-white text-xl">Loading game history...</div>
      </div>
    );
  }

  if (!gameData) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 flex items-center justify-center">
        <div className="text-white text-xl">Game not found</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-4">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="bg-gray-800 rounded-lg p-6 mb-6 shadow-lg">
          <button
            onClick={() => router.push("/dashboard")}
            className="flex items-center gap-2 text-gray-400 hover:text-white mb-4 transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </button>

          <h1 className="text-3xl font-bold text-white mb-4">Game History</h1>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <p className="text-gray-400 text-sm">Session ID</p>
              <p className="text-white font-mono">{gameData.session_id}</p>
            </div>
            <div>
              <p className="text-gray-400 text-sm">Host</p>
              <p className="text-white">@{gameData.host_handle}</p>
            </div>
            <div>
              <p className="text-gray-400 text-sm">Created</p>
              <p className="text-white">{formatDate(gameData.created_at)}</p>
            </div>
            <div>
              <p className="text-gray-400 text-sm">Status</p>
              <span
                className={`px-3 py-1 rounded-full text-sm font-medium ${
                  gameData.status === "completed"
                    ? "bg-green-900/30 text-green-400"
                    : "bg-blue-900/30 text-blue-400"
                }`}
              >
                {gameData.status}
              </span>
            </div>
          </div>

          {/* Participants */}
          <div className="mt-4">
            <p className="text-gray-400 text-sm mb-2">Participants</p>
            <div className="flex flex-wrap gap-2">
              {gameData.participants.map((participant: Participant) => (
                <div
                  key={participant.user_handle}
                  className="bg-gray-700 px-3 py-1 rounded-lg"
                >
                  <span className="text-white">@{participant.user_handle}</span>
                  {participant.character_name && (
                    <span className="text-gray-400 text-sm ml-2">
                      as {participant.character_name}
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Campaign Content */}
        {gameData.campaign_content && (
          <div className="bg-gray-800 rounded-lg p-6 mb-6 shadow-lg">
            <h2 className="text-2xl font-bold text-white mb-4">Campaign Story</h2>
            <div className="prose prose-invert max-w-none">
              <div className="text-gray-200 leading-relaxed whitespace-pre-wrap">
                {gameData.campaign_content}
              </div>
            </div>
          </div>
        )}

        {/* Event Timeline */}
        <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
          <h2 className="text-2xl font-bold text-white mb-6">Event Timeline</h2>

          {events.length === 0 ? (
            <p className="text-gray-400 text-center py-8">No events recorded</p>
          ) : (
            <div className="space-y-4">
              {events.map((event) => (
                <div
                  key={event.event_id}
                  className={`border-l-4 p-4 rounded-r-lg ${getEventColor(event.event_type)}`}
                >
                  <div className="flex items-start gap-3">
                    <div className="mt-1">{getEventIcon(event.event_type)}</div>
                    <div className="flex-1">
                      <div className="flex items-start justify-between mb-2">
                        <div>
                          <h3 className="text-white font-medium capitalize">
                            {event.event_type.replace(/_/g, " ")}
                          </h3>
                          <p className="text-gray-400 text-sm">
                            {formatDate(event.timestamp)}
                          </p>
                        </div>
                      </div>

                      {/* Event Data */}
                      {Object.keys(event.data).length > 0 && (
                        <div className="mt-2 bg-gray-900/50 p-3 rounded">
                          <p className="text-gray-400 text-xs mb-1">Event Data:</p>
                          <pre className="text-gray-300 text-xs overflow-x-auto">
                            {JSON.stringify(event.data, null, 2)}
                          </pre>
                        </div>
                      )}

                      {/* LLM Request/Response */}
                      {(event.llm_request || event.llm_response) && (
                        <div className="mt-3 space-y-2">
                          {event.llm_request && (
                            <details className="bg-gray-900/50 p-3 rounded">
                              <summary className="text-purple-400 text-sm font-medium cursor-pointer">
                                LLM Request
                              </summary>
                              <pre className="text-gray-300 text-xs mt-2 overflow-x-auto whitespace-pre-wrap">
                                {event.llm_request.substring(0, 500)}
                                {event.llm_request.length > 500 && "..."}
                              </pre>
                            </details>
                          )}
                          {event.llm_response && (
                            <details className="bg-gray-900/50 p-3 rounded">
                              <summary className="text-green-400 text-sm font-medium cursor-pointer">
                                LLM Response
                              </summary>
                              <pre className="text-gray-300 text-xs mt-2 overflow-x-auto whitespace-pre-wrap">
                                {event.llm_response.substring(0, 500)}
                                {event.llm_response.length > 500 && "..."}
                              </pre>
                            </details>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
