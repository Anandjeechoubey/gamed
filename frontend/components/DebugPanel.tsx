"use client";

import { useState } from "react";
import { Bug, X, ChevronDown, ChevronRight, Download } from "lucide-react";
import { getApiUrl } from "@/lib/api";

interface DebugPanelProps {
  sessionId: string;
}

interface DebugData {
  status: string;
  host_id: string;
  created_at: string;
  last_updated: string;
  campaign_progress: number;
  players: DebugPlayer[];
  world?: { content: string; content_length: number };
  character_narrative_web?: string;
  character_narrative_web_length?: number;
  campaign?: string;
  campaign_length?: number;
  narrative_graph?: NarrativeGraph;
  scenes: DebugScene[];
  events: DebugEvent[];
}

interface DebugPlayer {
  id: string;
  name: string;
  user_handle: string;
  status: string;
  character?: {
    name: string;
    description: string;
  };
  stats: {
    health: number;
    max_health: number;
    level: number;
    experience: number;
    inventory: string[];
  };
}

interface NarrativeGraph {
  title: string;
  description: string;
  main_themes: string[];
  starting_event_id: string;
  current_event_id: string;
  events: GraphEvent[];
  edges: GraphEdge[];
}

interface GraphEvent {
  id: string;
  name: string;
  type: string;
  narrative_purpose: string;
}

interface GraphEdge {
  from_event_id: string;
  to_event_id: string;
  condition: string;
}

interface DebugScene {
  scene_id: string;
  scene_number: number;
  title: string;
  description: string;
  status: string;
  objective: {
    description: string;
    completed: boolean;
  };
  actions: unknown[];
}

interface DebugEvent {
  event_id: string;
  event_type: string;
  timestamp: string;
  actor_id?: string;
  llm_metadata?: {
    model: string;
    operation: string;
  };
  llm_request?: string;
  llm_response?: string;
  data?: Record<string, unknown>;
}

export default function DebugPanel({ sessionId }: DebugPanelProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [debugData, setDebugData] = useState<DebugData | null>(null);
  const [loading, setLoading] = useState(false);
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({});

  const fetchDebugData = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${getApiUrl()}/api/sessions/${sessionId}/debug`);
      const data = await response.json();
      setDebugData(data);
      setIsOpen(true);
    } catch (error) {
      console.error("Failed to fetch debug data:", error);
      alert("Failed to fetch debug data");
    } finally {
      setLoading(false);
    }
  };

  const toggleSection = (section: string) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }));
  };

  const downloadDebugData = () => {
    if (!debugData) return;
    
    const dataStr = JSON.stringify(debugData, null, 2);
    const dataBlob = new Blob([dataStr], { type: "application/json" });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `game-debug-${sessionId}-${Date.now()}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const CollapsibleSection = ({ title, children, section }: { title: string; children: React.ReactNode; section: string }) => {
    const isExpanded = expandedSections[section];
    
    return (
      <div className="border-b border-gray-700">
        <button
          onClick={() => toggleSection(section)}
          className="w-full flex items-center justify-between p-3 hover:bg-gray-700 transition-colors"
        >
          <span className="font-semibold text-white">{title}</span>
          {isExpanded ? (
            <ChevronDown className="w-5 h-5 text-gray-400" />
          ) : (
            <ChevronRight className="w-5 h-5 text-gray-400" />
          )}
        </button>
        {isExpanded && (
          <div className="p-4 bg-gray-900 text-sm">
            {children}
          </div>
        )}
      </div>
    );
  };

  return (
    <>
      {/* Floating Debug Button */}
      <button
        onClick={fetchDebugData}
        disabled={loading}
        className="fixed bottom-4 right-4 bg-red-600 hover:bg-red-700 text-white p-3 rounded-full shadow-lg z-50 transition-all disabled:opacity-50"
        title="Open Debug Panel"
      >
        <Bug className="w-6 h-6" />
      </button>

      {/* Debug Panel Modal */}
      {isOpen && debugData && (
        <div className="fixed inset-0 bg-black/80 z-50 flex items-center justify-center p-4">
          <div className="bg-gray-800 rounded-lg w-full max-w-6xl h-[90vh] flex flex-col">
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b border-gray-700">
              <div className="flex items-center gap-3">
                <Bug className="w-6 h-6 text-red-500" />
                <div>
                  <h2 className="text-xl font-bold text-white">Debug Panel</h2>
                  <p className="text-sm text-gray-400">Session: {sessionId}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={downloadDebugData}
                  className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg flex items-center gap-2 transition-colors"
                >
                  <Download className="w-4 h-4" />
                  Download JSON
                </button>
                <button
                  onClick={() => setIsOpen(false)}
                  className="text-gray-400 hover:text-white transition-colors"
                >
                  <X className="w-6 h-6" />
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto">
              {/* Session Info */}
              <CollapsibleSection title="Session Info" section="session">
                <div className="space-y-2 text-gray-300">
                  <p><strong>Status:</strong> {debugData.status}</p>
                  <p><strong>Host ID:</strong> {debugData.host_id}</p>
                  <p><strong>Created:</strong> {new Date(debugData.created_at).toLocaleString()}</p>
                  <p><strong>Last Updated:</strong> {new Date(debugData.last_updated).toLocaleString()}</p>
                  <p><strong>Campaign Progress:</strong> {debugData.campaign_progress}%</p>
                </div>
              </CollapsibleSection>

              {/* Players */}
              <CollapsibleSection title={`Players (${debugData.players.length})`} section="players">
                <div className="space-y-4">
                  {debugData.players.map((player: DebugPlayer) => (
                    <div key={player.id} className="bg-gray-800 p-3 rounded">
                      <p className="text-white font-semibold">{player.name} (@{player.user_handle})</p>
                      <p className="text-gray-400 text-xs">ID: {player.id} | Status: {player.status}</p>
                      {player.character && (
                        <div className="mt-2 text-gray-300 text-sm">
                          <p><strong>Character:</strong> {player.character.name}</p>
                          <p className="text-xs">{player.character.description}</p>
                        </div>
                      )}
                      <div className="mt-2 text-sm">
                        <p className="text-green-400">HP: {player.stats.health}/{player.stats.max_health}</p>
                        <p className="text-purple-400">Level: {player.stats.level} | XP: {player.stats.experience}</p>
                        {player.stats.inventory.length > 0 && (
                          <p className="text-yellow-400">Items: {player.stats.inventory.join(", ")}</p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </CollapsibleSection>

              {/* World */}
              {debugData.world && (
                <CollapsibleSection title={`World (${debugData.world.content_length} chars)`} section="world">
                  <pre className="whitespace-pre-wrap text-gray-300 text-xs">{debugData.world.content}</pre>
                </CollapsibleSection>
              )}

              {/* Character Narrative Web */}
              {debugData.character_narrative_web && (
                <CollapsibleSection 
                  title={`Character Narrative Web (${debugData.character_narrative_web_length} chars)`} 
                  section="char_web"
                >
                  <pre className="whitespace-pre-wrap text-gray-300 text-xs">{debugData.character_narrative_web}</pre>
                </CollapsibleSection>
              )}

              {/* Campaign */}
              {debugData.campaign && (
                <CollapsibleSection 
                  title={`Campaign Narrative (${debugData.campaign_length} chars)`} 
                  section="campaign"
                >
                  <pre className="whitespace-pre-wrap text-gray-300 text-xs">{debugData.campaign}</pre>
                </CollapsibleSection>
              )}

              {/* Narrative Graph */}
              {debugData.narrative_graph && (
                <CollapsibleSection 
                  title={`Narrative Graph (${debugData.narrative_graph.events.length} events, ${debugData.narrative_graph.edges.length} edges)`} 
                  section="graph"
                >
                  <div className="space-y-4">
                    <div className="text-gray-300">
                      <p><strong>Title:</strong> {debugData.narrative_graph.title}</p>
                      <p><strong>Description:</strong> {debugData.narrative_graph.description}</p>
                      <p><strong>Themes:</strong> {debugData.narrative_graph.main_themes.join(", ")}</p>
                      <p><strong>Starting Event:</strong> {debugData.narrative_graph.starting_event_id}</p>
                      <p><strong className="text-yellow-400">Current Event:</strong> {debugData.narrative_graph.current_event_id}</p>
                    </div>
                    
                    <div>
                      <h4 className="font-bold text-white mb-2">Events:</h4>
                      {debugData.narrative_graph.events.map((event: GraphEvent) => (
                        <div key={event.id} className={`bg-gray-800 p-3 rounded mb-2 ${event.id === debugData.narrative_graph?.current_event_id ? 'border-2 border-yellow-500' : ''}`}>
                          <p className="text-white font-semibold">{event.id}: {event.name}</p>
                          <p className="text-xs text-gray-400">{event.type}</p>
                          <p className="text-sm text-gray-300 mt-1">{event.narrative_purpose}</p>
                        </div>
                      ))}
                    </div>

                    <div>
                      <h4 className="font-bold text-white mb-2">Edges:</h4>
                      {debugData.narrative_graph.edges.map((edge: GraphEdge, idx) => (
                        <div key={idx} className="bg-gray-800 p-2 rounded mb-1 text-sm text-gray-300">
                          <p>{edge.from_event_id} → {edge.to_event_id}</p>
                          <p className="text-xs text-blue-400">Condition: {edge.condition}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </CollapsibleSection>
              )}

              {/* Scenes */}
              <CollapsibleSection title={`Scenes (${debugData.scenes.length})`} section="scenes">
                <div className="space-y-4">
                  {debugData.scenes.map((scene: DebugScene) => (
                    <div key={scene.scene_id} className="bg-gray-800 p-3 rounded">
                      <p className="text-white font-semibold">Scene {scene.scene_number}: {scene.title}</p>
                      <p className="text-xs text-gray-400">Status: {scene.status} | ID: {scene.scene_id}</p>
                      <p className="text-sm text-gray-300 mt-2">{scene.description}</p>
                      <p className="text-sm text-blue-400 mt-2">
                        <strong>Objective:</strong> {scene.objective.description}
                        {scene.objective.completed && <span className="text-green-400 ml-2">✓ Completed</span>}
                      </p>
                      {scene.actions.length > 0 && (
                        <div className="mt-2">
                          <p className="text-xs text-gray-400">{scene.actions.length} actions</p>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </CollapsibleSection>

              {/* Event Log */}
              <CollapsibleSection title={`Event Log (${debugData.events.length} events)`} section="events">
                <div className="space-y-2">
                  {debugData.events.map((event: DebugEvent) => (
                    <div key={event.event_id} className="bg-gray-800 p-3 rounded">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-white font-semibold">{event.event_type}</span>
                        <span className="text-xs text-gray-400">{new Date(event.timestamp).toLocaleString()}</span>
                      </div>
                      {event.actor_id && <p className="text-xs text-gray-400">Actor: {event.actor_id}</p>}
                      
                      {event.llm_metadata && (
                        <p className="text-xs text-purple-400 mt-1">
                          Model: {event.llm_metadata.model} | Operation: {event.llm_metadata.operation}
                        </p>
                      )}
                      
                      {event.llm_request && (
                        <details className="mt-2">
                          <summary className="text-xs text-blue-400 cursor-pointer">LLM Request ({event.llm_request.length} chars)</summary>
                          <pre className="text-xs text-gray-300 mt-1 whitespace-pre-wrap">{event.llm_request}</pre>
                        </details>
                      )}
                      
                      {event.llm_response && (
                        <details className="mt-2">
                          <summary className="text-xs text-green-400 cursor-pointer">LLM Response ({event.llm_response.length} chars)</summary>
                          <pre className="text-xs text-gray-300 mt-1 whitespace-pre-wrap">{event.llm_response}</pre>
                        </details>
                      )}
                      
                      {event.data && Object.keys(event.data).length > 0 && (
                        <details className="mt-2">
                          <summary className="text-xs text-yellow-400 cursor-pointer">Event Data</summary>
                          <pre className="text-xs text-gray-300 mt-1">{JSON.stringify(event.data, null, 2)}</pre>
                        </details>
                      )}
                    </div>
                  ))}
                </div>
              </CollapsibleSection>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
