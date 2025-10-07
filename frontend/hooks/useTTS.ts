/**
 * React Hook for Text-to-Speech using ElevenLabs
 * Easy integration with D&D game narration
 * Provides high-quality, natural-sounding voices
 */

import { useState, useCallback, useEffect, useRef } from "react";
import { TTSClient, TTSOptions } from "@/lib/ttsClient";

export interface UseTTSOptions {
  autoPlay?: boolean;
  voicePreset?: TTSOptions["voicePreset"];
  speed?: number;
  onError?: (error: Error) => void;
}

export interface UseTTSReturn {
  speak: (text: string, options?: Partial<TTSOptions>) => Promise<void>;
  stop: () => void;
  pause: () => void;
  resume: () => void;
  isPlaying: boolean;
  isLoading: boolean;
  error: Error | null;
  isHealthy: boolean;
}

export function useTTS(options: UseTTSOptions = {}): UseTTSReturn {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [isHealthy, setIsHealthy] = useState(true);

  const clientRef = useRef<TTSClient>();
  const isSpeakingRef = useRef(false);

  // Initialize TTS client
  useEffect(() => {
    if (!clientRef.current) {
      clientRef.current = new TTSClient();

      // Check health on mount
      clientRef.current.checkHealth().then(setIsHealthy);
    }
  }, []);

  const speak = useCallback(
    async (text: string, speakOptions?: Partial<TTSOptions>) => {
      if (!clientRef.current) return;

      setIsLoading(true);
      setError(null);

      try {
        await clientRef.current.speak({
          text,
          voicePreset: speakOptions?.voicePreset || options.voicePreset || "narrator",
          speed: speakOptions?.speed || options.speed || 1.0,
          pitch: speakOptions?.pitch || 1.0,
          emotion: speakOptions?.emotion || "neutral",
          stream: speakOptions?.stream !== false,
          onStart: () => {
            setIsPlaying(true);
            setIsLoading(false);
          },
          onEnd: () => {
            setIsPlaying(false);
          },
          onError: (err) => {
            setError(err);
            setIsPlaying(false);
            setIsLoading(false);
            options.onError?.(err);
          },
        });
      } catch (err) {
        const error = err as Error;
        setError(error);
        setIsLoading(false);
        options.onError?.(error);
      }
    },
    [options]
  );

  const stop = useCallback(() => {
    clientRef.current?.stop();
    setIsPlaying(false);
  }, []);

  const pause = useCallback(() => {
    clientRef.current?.pause();
    setIsPlaying(false);
  }, []);

  const resume = useCallback(() => {
    clientRef.current?.resume();
    setIsPlaying(true);
  }, []);

  return {
    speak,
    stop,
    pause,
    resume,
    isPlaying,
    isLoading,
    error,
    isHealthy,
  };
}

/**
 * Hook specifically for D&D narration
 * Pre-configured with narrator voice
 */
export function useNarrator() {
  return useTTS({
    voicePreset: "narrator",
    speed: 1.5, // Slightly slower for dramatic effect
  });
}

/**
 * Hook for character dialogue
 */
export function useCharacterVoice(characterName?: string) {
  // Could map character names to voice presets
  const voicePreset = characterName?.toLowerCase().includes("villain")
    ? "villainous"
    : characterName?.toLowerCase().includes("hero")
      ? "heroic"
      : "cheerful";

  return useTTS({
    voicePreset,
    speed: 1.0,
  });
}
