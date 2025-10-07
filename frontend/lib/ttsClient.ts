/**
 * Text-to-Speech Client using ElevenLabs
 * Handles streaming audio playback with high-quality voices
 */

import { ElevenLabsClient } from "@elevenlabs/elevenlabs-js";

export interface TTSOptions {
  text: string;
  voicePreset?: "narrator" | "heroic" | "villainous" | "mysterious" | "cheerful" | "elderly" | "female_warrior" | "male_warrior";
  speed?: number;
  pitch?: number;
  emotion?: "neutral" | "excited" | "sad" | "angry" | "mysterious";
  stream?: boolean;
  onStart?: () => void;
  onEnd?: () => void;
  onError?: (error: Error) => void;
}

// Voice mapping: D&D presets to ElevenLabs voice IDs
const VOICE_MAP: Record<string, string> = {
  narrator: "cgSgspJ2msm6clMCkdW9", // Brian - Deep, authoritative
  heroic: "pqHfZKP75CvOlQylNhV4", // Bill - Strong, confident  
  villainous: "EXAVITQu4vr4xnSDxMaL", // Bella - Dark, mysterious
  mysterious: "ThT5KcBeYPX3keUQqHPh", // Dorothy - Soft, enigmatic
  cheerful: "jBpfuIE2acCO8z3wKNLl", // Gigi - Upbeat, friendly
  elderly: "VR6AewLTigWG4xSOukaG", // Arnold - Wise, older
  female_warrior: "XB0fDUnXU5powFXDhCwa", // Charlotte - Strong female
  male_warrior: "pqHfZKP75CvOlQylNhV4", // Bill - Male warrior
};

export class TTSClient {
  private client: ElevenLabsClient;
  private currentAudio: HTMLAudioElement | null = null;
  private audioContext: AudioContext | null = null;
  private isPlaying: boolean = false;
  private apiKey: string;

  constructor(apiKey?: string) {
    this.apiKey = apiKey || process.env.NEXT_PUBLIC_ELEVENLABS_API_KEY || "";
    
    if (!this.apiKey) {
      console.warn("ElevenLabs API key not found. TTS will not work.");
    }
    
    this.client = new ElevenLabsClient({
      apiKey: this.apiKey,
    });
  }

  /**
   * Generate and play speech from text using ElevenLabs
   */
  async speak(options: TTSOptions): Promise<void> {
    try {
      // Stop any currently playing audio
      this.stop();

      if (!this.apiKey) {
        throw new Error("ElevenLabs API key not configured");
      }

      options.onStart?.();

      // Get voice ID from preset
      const voiceId = VOICE_MAP[options.voicePreset || "narrator"];
      
      // Generate audio using ElevenLabs
      const audioStream = await this.client.textToSpeech.convert(voiceId, {
        text: options.text,
        modelId: "eleven_turbo_v2_5", // Fast, high-quality model
        voiceSettings: {
          stability: 0.5,
          similarityBoost: 0.75,
          style: 0.5,
          useSpeakerBoost: true,
        },
      });

      // Convert stream to blob
      const chunks: Uint8Array[] = [];
      const reader = audioStream.getReader();
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
      }
      
      const audioBlob = new Blob(chunks, { type: "audio/mpeg" });
      await this.playAudioBlob(audioBlob, options);

    } catch (error) {
      console.error("TTS Error:", error);
      options.onError?.(error as Error);
    }
  }


  /**
   * Play audio blob
   */
  private async playAudioBlob(blob: Blob, options: TTSOptions): Promise<void> {
    return new Promise((resolve, reject) => {
      const audioUrl = URL.createObjectURL(blob);
      this.currentAudio = new Audio(audioUrl);
      
      this.currentAudio.onended = () => {
        URL.revokeObjectURL(audioUrl);
        this.isPlaying = false;
        options.onEnd?.();
        resolve();
      };

      this.currentAudio.onerror = (error) => {
        URL.revokeObjectURL(audioUrl);
        this.isPlaying = false;
        options.onError?.(new Error("Audio playback failed"));
        reject(error);
      };

      this.currentAudio.play().then(() => {
        this.isPlaying = true;
      }).catch(reject);
    });
  }

  /**
   * Stop current audio playback
   */
  stop(): void {
    if (this.currentAudio) {
      this.currentAudio.pause();
      this.currentAudio.currentTime = 0;
      this.currentAudio = null;
      this.isPlaying = false;
    }
  }

  /**
   * Pause current audio
   */
  pause(): void {
    if (this.currentAudio) {
      this.currentAudio.pause();
      this.isPlaying = false;
    }
  }

  /**
   * Resume paused audio
   */
  resume(): void {
    if (this.currentAudio) {
      this.currentAudio.play();
      this.isPlaying = true;
    }
  }

  /**
   * Get playing status
   */
  get playing(): boolean {
    return this.isPlaying;
  }

  /**
   * Check service health (ElevenLabs API availability)
   */
  async checkHealth(): Promise<boolean> {
    try {
      if (!this.apiKey) {
        return false;
      }
      
      // Try to get user info to verify API key works
      await this.client.user.get();
      return true;
    } catch (error) {
      console.error("Health check failed:", error);
      return false;
    }
  }

  /**
   * Get available voices from ElevenLabs
   */
  async getVoices(): Promise<Record<string, string>> {
    try {
      const voices = await this.client.voices.getAll();
      const voiceMap: Record<string, string> = {};
      
      voices.voices?.forEach((voice) => {
        if (voice.voiceId && voice.name) {
          voiceMap[voice.voiceId] = voice.name;
        }
      });
      
      return voiceMap;
    } catch (error) {
      console.error("Failed to fetch voices:", error);
      return {};
    }
  }
}

// Singleton instance
export const ttsClient = new TTSClient();
