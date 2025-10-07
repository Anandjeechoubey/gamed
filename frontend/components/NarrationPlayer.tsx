/**
 * Narration Player Component
 * Auto-plays scene descriptions and action narrations using ElevenLabs TTS
 * Provides high-quality, natural-sounding narration for D&D games
 */

"use client";

import { useEffect, useState, useRef } from "react";
import { Volume2, VolumeX, Play, Pause } from "lucide-react";
import { useNarrator } from "@/hooks/useTTS";

interface NarrationPlayerProps {
  text: string;
  autoPlay?: boolean;
  onComplete?: () => void;
  className?: string;
}

export function NarrationPlayer({
  text,
  autoPlay = false,
  onComplete,
  className = "",
}: NarrationPlayerProps) {
  const { speak, stop, pause, resume, isPlaying, isLoading, error } = useNarrator();
  const [hasPlayed, setHasPlayed] = useState(false);
  const [loadingProgress, setLoadingProgress] = useState(0);
  const isPlayingRef = useRef(false);
  const currentTextRef = useRef("");
  
  // Estimate loading time based on text length
  const estimatedSeconds = Math.ceil(text.length / 30); // ~30 chars per second of generation

  useEffect(() => {
    // Prevent duplicate calls for the same text
    if (autoPlay && text && !hasPlayed && !isPlayingRef.current && currentTextRef.current !== text) {
      isPlayingRef.current = true;
      currentTextRef.current = text;
      
      speak(text).then(() => {
        setHasPlayed(true);
        isPlayingRef.current = false;
        onComplete?.();
      }).catch((err) => {
        console.error("Narration error:", err);
        isPlayingRef.current = false;
      });
    }
    
    // Cleanup on unmount
    return () => {
      if (isPlayingRef.current) {
        stop();
        isPlayingRef.current = false;
      }
    };
  }, [text, autoPlay, hasPlayed]);  // Removed speak, onComplete, stop from deps to prevent re-runs

  const handlePlay = () => {
    if (!hasPlayed) {
      speak(text).then(() => {
        setHasPlayed(true);
        onComplete?.();
      });
    } else {
      resume();
    }
  };

  return (
    <div className={`flex items-center gap-3 ${className}`}>
      {/* Waveform Animation */}
      {isPlaying && (
        <div className="flex items-center gap-1">
          <div className="w-1 bg-blue-400 rounded-full animate-pulse" style={{ height: "12px", animationDelay: "0ms" }} />
          <div className="w-1 bg-blue-400 rounded-full animate-pulse" style={{ height: "20px", animationDelay: "150ms" }} />
          <div className="w-1 bg-blue-400 rounded-full animate-pulse" style={{ height: "16px", animationDelay: "300ms" }} />
          <div className="w-1 bg-blue-400 rounded-full animate-pulse" style={{ height: "24px", animationDelay: "450ms" }} />
          <div className="w-1 bg-blue-400 rounded-full animate-pulse" style={{ height: "14px", animationDelay: "600ms" }} />
        </div>
      )}

      {/* Control Buttons */}
      <div className="flex items-center gap-2">
        {!isPlaying && !isLoading && (
          <button
            onClick={handlePlay}
            className="flex items-center gap-2 px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors text-sm font-medium"
            title="Play narration"
          >
            <Play className="w-4 h-4" />
            <span>Listen</span>
          </button>
        )}

        {isPlaying && (
          <button
            onClick={pause}
            className="flex items-center gap-2 px-3 py-2 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg transition-colors text-sm font-medium"
            title="Pause"
          >
            <Pause className="w-4 h-4" />
            <span>Pause</span>
          </button>
        )}

        {isLoading && (
          <div className="flex items-center gap-2 px-3 py-2 bg-gray-600 text-white rounded-lg text-sm">
            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
            <span>Generating audio... (~{estimatedSeconds}s)</span>
          </div>
        )}

        {(isPlaying || hasPlayed) && (
          <button
            onClick={stop}
            className="p-2 hover:bg-gray-600 rounded-lg transition-colors text-red-400"
            title="Stop"
          >
            <VolumeX className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Error Display */}
      {error && (
        <span className="text-red-400 text-sm">
          Narration unavailable
        </span>
      )}

      {/* Status Text */}
      {isPlaying && (
        <span className="text-blue-400 text-sm animate-pulse">
          ♪ Playing narration...
        </span>
      )}
    </div>
  );
}

/**
 * Scene Description with Auto-Narration
 */
export function SceneWithNarration({
  title,
  description,
  autoPlay = true,
}: {
  title: string;
  description: string;
  autoPlay?: boolean;
}) {
  return (
    <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
      <div className="flex items-start justify-between mb-4">
        <h2 className="text-2xl font-bold text-white">{title}</h2>
        <NarrationPlayer text={description} autoPlay={autoPlay} />
      </div>
      
      <div className="prose prose-invert max-w-none">
        <p className="text-gray-200 leading-relaxed whitespace-pre-wrap">
          {description}
        </p>
      </div>
    </div>
  );
}

/**
 * Action Result with Narration
 */
export function ActionNarration({
  playerName,
  actionText,
  narration,
  autoPlay = true,
}: {
  playerName: string;
  actionText: string;
  narration: string;
  autoPlay?: boolean;
}) {
  const [showNarration, setShowNarration] = useState(false);

  return (
    <div className="border-l-4 border-blue-500 pl-4 py-3 bg-gray-900/50 rounded-r-lg">
      <div className="flex items-start justify-between mb-2">
        <p className="text-blue-400 font-semibold">
          {playerName}: "{actionText}"
        </p>
        <button
          onClick={() => setShowNarration(!showNarration)}
          className="text-xs text-gray-400 hover:text-white transition-colors"
        >
          {showNarration ? "Hide" : "Show"} response
        </button>
      </div>

      {showNarration && (
        <div className="mt-2 space-y-2">
          <div className="text-gray-300 italic bg-black/20 rounded p-3">
            {narration}
          </div>
          <NarrationPlayer
            text={narration}
            autoPlay={autoPlay}
            className="justify-end"
          />
        </div>
      )}
    </div>
  );
}
