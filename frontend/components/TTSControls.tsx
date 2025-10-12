/**
 * TTS Controls Component
 * Provides UI controls for ElevenLabs text-to-speech narration
 * Includes voice selection, speed control, and playback controls
 */

"use client";

import { useState } from "react";
import { Volume2, VolumeX, Pause, Play, Settings } from "lucide-react";
import { useTTS } from "@/hooks/useTTS";

interface TTSControlsProps {
  text?: string;
  autoPlay?: boolean;
  voicePreset?: "narrator" | "heroic" | "villainous" | "mysterious" | "cheerful";
  className?: string;
}

export function TTSControls({
  text,
  autoPlay = false,
  voicePreset = "narrator",
  className = "",
}: TTSControlsProps) {
  const { speak, stop, pause, resume, isPlaying, isLoading, isHealthy } = useTTS({
    voicePreset,
    autoPlay,
  });

  const [showSettings, setShowSettings] = useState(false);
  const [speed, setSpeed] = useState(1.0);
  const [selectedVoice, setSelectedVoice] = useState(voicePreset);

  const handleSpeak = () => {
    if (text) {
      speak(text, { voicePreset: selectedVoice, speed });
    }
  };

  const handleTogglePlay = () => {
    if (isPlaying) {
      pause();
    } else if (text) {
      resume();
    }
  };

  if (!isHealthy) {
    return (
      <div className={`flex items-center gap-2 text-yellow-500 text-sm ${className}`}>
        <VolumeX className="w-4 h-4" />
        <span>TTS service unavailable</span>
      </div>
    );
  }

  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {/* Main Controls */}
      <div className="flex items-center gap-2 bg-gray-700 rounded-lg p-2">
        {!isPlaying && !isLoading && (
          <button
            onClick={handleSpeak}
            disabled={!text}
            className="p-2 hover:bg-gray-600 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            title="Play narration"
          >
            <Volume2 className="w-5 h-5 text-blue-400" />
          </button>
        )}

        {isPlaying && (
          <button
            onClick={handleTogglePlay}
            className="p-2 hover:bg-gray-600 rounded-lg transition-colors"
            title="Pause"
          >
            <Pause className="w-5 h-5 text-yellow-400" />
          </button>
        )}

        {isLoading && (
          <div className="p-2">
            <div className="w-5 h-5 border-2 border-blue-400 border-t-transparent rounded-full animate-spin" />
          </div>
        )}

        {(isPlaying || isLoading) && (
          <button
            onClick={stop}
            className="p-2 hover:bg-gray-600 rounded-lg transition-colors"
            title="Stop"
          >
            <VolumeX className="w-5 h-5 text-red-400" />
          </button>
        )}

        {/* Settings Button */}
        <button
          onClick={() => setShowSettings(!showSettings)}
          className="p-2 hover:bg-gray-600 rounded-lg transition-colors"
          title="Settings"
        >
          <Settings className="w-5 h-5 text-gray-400" />
        </button>
      </div>

      {/* Settings Panel */}
      {showSettings && (
        <div className="absolute mt-2 top-full left-0 bg-gray-800 border border-gray-600 rounded-lg p-4 shadow-lg z-10 min-w-[250px]">
          <h3 className="text-white font-bold mb-3">Narration Settings</h3>
          
          {/* Voice Selection */}
          <div className="mb-3">
            <label className="text-gray-300 text-sm mb-1 block">Voice</label>
            <select
              value={selectedVoice}
              onChange={(e) => setSelectedVoice(e.target.value as any)}
              className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm"
            >
              <option value="narrator">Narrator</option>
              <option value="heroic">Heroic</option>
              <option value="villainous">Villainous</option>
              <option value="mysterious">Mysterious</option>
              <option value="cheerful">Cheerful</option>
            </select>
          </div>

          {/* Speed Control */}
          <div className="mb-3">
            <label className="text-gray-300 text-sm mb-1 block">
              Speed: {speed.toFixed(1)}x
            </label>
            <input
              type="range"
              min="0.5"
              max="2.0"
              step="0.1"
              value={speed}
              onChange={(e) => setSpeed(parseFloat(e.target.value))}
              className="w-full"
            />
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Inline TTS Button - Compact version
 */
export function TTSButton({ text, voicePreset = "narrator" }: { text: string; voicePreset?: any }) {
  const { speak, isPlaying, isLoading } = useTTS({ voicePreset });

  return (
    <button
      onClick={() => speak(text)}
      disabled={isPlaying || isLoading}
      className="p-1 hover:bg-gray-600 rounded transition-colors disabled:opacity-50"
      title="Play narration"
    >
      {isLoading ? (
        <div className="w-4 h-4 border-2 border-blue-400 border-t-transparent rounded-full animate-spin" />
      ) : (
        <Volume2 className="w-4 h-4 text-blue-400" />
      )}
    </button>
  );
}
