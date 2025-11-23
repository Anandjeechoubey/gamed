"use client";

import { Sparkles } from "lucide-react";

interface TransitionSceneProps {
  scene: {
    scene_id: string;
    title: string;
    description: string;
    objective?: {
      description: string;
    };
  };
  onReady: () => void;
}

export default function TransitionSceneView({ scene, onReady }: TransitionSceneProps) {
  return (
    <div className="fixed inset-0 bg-gradient-to-br from-indigo-950 via-purple-950 to-gray-900 flex items-center justify-center z-40 animate-fade-in">
      <div className="max-w-3xl mx-auto px-6 py-10">
        {/* Transition indicator */}
        <div className="flex items-center justify-center gap-3 mb-8">
          <div className="h-px w-16 bg-gradient-to-r from-transparent to-purple-400"></div>
          <Sparkles className="w-6 h-6 text-purple-400 animate-pulse" />
          <span className="text-purple-300 font-semibold tracking-wider text-sm uppercase">
            Transition
          </span>
          <Sparkles className="w-6 h-6 text-purple-400 animate-pulse" />
          <div className="h-px w-16 bg-gradient-to-l from-transparent to-purple-400"></div>
        </div>

        {/* Scene title */}
        <h2 className="text-4xl md:text-5xl font-bold text-center mb-8 text-transparent bg-clip-text bg-gradient-to-r from-purple-200 to-indigo-200">
          {scene.title}
        </h2>

        {/* Scene description */}
        <div className="bg-black/30 border border-purple-500/30 rounded-xl p-6 md:p-8 mb-8 backdrop-blur-md">
          <div className="prose prose-invert prose-lg max-w-none">
            {scene.description.split('\n').map((paragraph, idx) => (
              <p key={idx} className="text-gray-200 leading-relaxed mb-4 last:mb-0">
                {paragraph}
              </p>
            ))}
          </div>
        </div>

        {/* Roleplay prompt */}
        {scene.objective && (
          <div className="bg-indigo-900/40 border border-indigo-500/40 rounded-lg p-6 mb-8">
            <p className="text-indigo-200 text-center font-medium italic">
              "{scene.objective.description}"
            </p>
          </div>
        )}

        {/* Ready button */}
        <div className="flex justify-center">
          <button
            onClick={onReady}
            className="bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white px-10 py-4 rounded-lg font-semibold text-lg transition-all duration-300 shadow-lg hover:shadow-purple-500/50 hover:scale-105"
          >
            I'm Ready
          </button>
        </div>

        {/* Subtle background effects */}
        <div className="fixed inset-0 pointer-events-none z-[-1]">
          <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-purple-500/10 rounded-full blur-3xl animate-float"></div>
          <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-indigo-500/10 rounded-full blur-3xl animate-float-delayed"></div>
        </div>
      </div>

      <style jsx>{`
        @keyframes fade-in {
          from {
            opacity: 0;
          }
          to {
            opacity: 1;
          }
        }
        
        @keyframes float {
          0%, 100% {
            transform: translateY(0px);
          }
          50% {
            transform: translateY(-20px);
          }
        }
        
        @keyframes float-delayed {
          0%, 100% {
            transform: translateY(0px);
          }
          50% {
            transform: translateY(20px);
          }
        }
        
        .animate-fade-in {
          animation: fade-in 0.8s ease-out;
        }
        
        .animate-float {
          animation: float 8s ease-in-out infinite;
        }
        
        .animate-float-delayed {
          animation: float-delayed 10s ease-in-out infinite;
        }
      `}</style>
    </div>
  );
}
