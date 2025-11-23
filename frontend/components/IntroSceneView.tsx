"use client";

import { ArrowRight } from "lucide-react";

interface IntroSceneProps {
  scene: {
    scene_id: string;
    title: string;
    description: string;
    objective?: {
      description: string;
    };
  };
  characterName: string;
  onContinue: () => void;
}

export default function IntroSceneView({ scene, characterName, onContinue }: IntroSceneProps) {
  return (
    <div className="fixed inset-0 bg-gradient-to-b from-gray-900 via-gray-800 to-black flex items-center justify-center z-50">
      <div className="max-w-4xl mx-auto px-8 py-12 animate-fade-in">
        {/* Character name label */}
        <div className="text-center mb-8">
          <div className="inline-block bg-amber-500/20 border border-amber-500/50 rounded-full px-6 py-2">
            <span className="text-amber-300 font-semibold tracking-wide">{characterName}</span>
          </div>
        </div>

        {/* Scene title */}
        <h1 className="text-5xl md:text-6xl font-bold text-center mb-8 bg-gradient-to-r from-amber-200 via-amber-100 to-amber-200 bg-clip-text text-transparent animate-pulse-slow">
          {scene.title}
        </h1>

        {/* Flashback indicator */}
        <div className="text-center mb-12">
          <p className="text-gray-400 italic text-lg">— A Memory from the Past —</p>
        </div>

        {/* Scene description */}
        <div className="bg-black/40 border border-gray-700 rounded-lg p-8 mb-12 backdrop-blur-sm">
          <div className="prose prose-invert prose-lg max-w-none">
            {scene.description.split('\n').map((paragraph, idx) => (
              <p key={idx} className="text-gray-200 leading-relaxed mb-4 last:mb-0">
                {paragraph}
              </p>
            ))}
          </div>
        </div>

        {/* Objective/insight */}
        {scene.objective && (
          <div className="text-center mb-12">
            <p className="text-gray-400 italic text-sm">{scene.objective.description}</p>
          </div>
        )}

        {/* Continue button */}
        <div className="flex justify-center">
          <button
            onClick={onContinue}
            className="group bg-gradient-to-r from-amber-600 to-amber-700 hover:from-amber-500 hover:to-amber-600 text-white px-8 py-4 rounded-lg font-semibold text-lg transition-all duration-300 shadow-lg hover:shadow-amber-500/50 flex items-center gap-3"
          >
            Continue to Adventure
            <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </button>
        </div>
      </div>

      <style jsx>{`
        @keyframes fade-in {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        @keyframes pulse-slow {
          0%, 100% {
            opacity: 1;
          }
          50% {
            opacity: 0.8;
          }
        }
        
        .animate-fade-in {
          animation: fade-in 1s ease-out;
        }
        
        .animate-pulse-slow {
          animation: pulse-slow 3s ease-in-out infinite;
        }
      `}</style>
    </div>
  );
}
