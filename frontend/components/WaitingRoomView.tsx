"use client";

import { Clock, Users } from "lucide-react";

interface WaitingRoomProps {
  waitingFor: string[];
  transitionScene?: {
    title: string;
    description: string;
  };
  nextEventName: string;
}

export default function WaitingRoomView({ waitingFor, transitionScene, nextEventName }: WaitingRoomProps) {
  return (
    <div className="fixed inset-0 bg-gradient-to-br from-gray-900 via-blue-950 to-gray-900 flex items-center justify-center z-40">
      <div className="max-w-2xl mx-auto px-6 py-10 text-center">
        {/* Waiting icon */}
        <div className="mb-8 flex justify-center">
          <div className="relative">
            <Clock className="w-20 h-20 text-blue-400 animate-pulse" />
            <div className="absolute inset-0 animate-ping">
              <Clock className="w-20 h-20 text-blue-400 opacity-20" />
            </div>
          </div>
        </div>

        {/* Waiting message */}
        <h2 className="text-4xl md:text-5xl font-bold mb-4 text-transparent bg-clip-text bg-gradient-to-r from-blue-200 to-cyan-200">
          Waiting for Others
        </h2>

        <p className="text-xl text-gray-300 mb-8">
          The next event requires all adventurers to be present
        </p>

        {/* Next event info */}
        <div className="bg-blue-900/30 border border-blue-500/30 rounded-lg p-6 mb-8">
          <div className="flex items-center justify-center gap-2 mb-3">
            <Users className="w-5 h-5 text-blue-300" />
            <h3 className="text-lg font-semibold text-blue-200">Next Event</h3>
          </div>
          <p className="text-2xl font-bold text-white">{nextEventName}</p>
        </div>

        {/* Players waiting for */}
        <div className="bg-black/40 border border-gray-700 rounded-lg p-6 mb-8">
          <p className="text-gray-400 mb-4">Waiting for:</p>
          <div className="flex flex-wrap justify-center gap-3">
            {waitingFor.map((playerName, idx) => (
              <div
                key={idx}
                className="bg-gray-800 border border-gray-600 rounded-full px-4 py-2 flex items-center gap-2"
              >
                <div className="w-2 h-2 bg-yellow-400 rounded-full animate-pulse"></div>
                <span className="text-gray-200 font-medium">{playerName}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Transition scene if available */}
        {transitionScene && (
          <div className="bg-gray-800/50 border border-gray-600 rounded-lg p-6">
            <h4 className="text-lg font-semibold text-gray-200 mb-3">{transitionScene.title}</h4>
            <div className="prose prose-sm prose-invert max-w-none">
              <p className="text-gray-300 text-sm leading-relaxed">
                {transitionScene.description}
              </p>
            </div>
            <p className="text-xs text-gray-500 mt-4 italic">
              While you wait, feel free to roleplay and interact with other characters...
            </p>
          </div>
        )}

        {/* Loading dots */}
        <div className="mt-8 flex justify-center gap-2">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="w-3 h-3 bg-blue-400 rounded-full animate-bounce"
              style={{ animationDelay: `${i * 0.15}s` }}
            ></div>
          ))}
        </div>
      </div>

      {/* Ambient background effects */}
      <div className="fixed inset-0 pointer-events-none z-[-1]">
        <div className="absolute top-1/3 left-1/3 w-96 h-96 bg-blue-500/5 rounded-full blur-3xl animate-pulse-slow"></div>
        <div className="absolute bottom-1/3 right-1/3 w-96 h-96 bg-cyan-500/5 rounded-full blur-3xl animate-pulse-slow-delayed"></div>
      </div>

      <style jsx>{`
        @keyframes pulse-slow {
          0%, 100% {
            opacity: 0.3;
          }
          50% {
            opacity: 0.6;
          }
        }
        
        @keyframes pulse-slow-delayed {
          0%, 100% {
            opacity: 0.6;
          }
          50% {
            opacity: 0.3;
          }
        }
        
        .animate-pulse-slow {
          animation: pulse-slow 4s ease-in-out infinite;
        }
        
        .animate-pulse-slow-delayed {
          animation: pulse-slow-delayed 5s ease-in-out infinite;
        }
      `}</style>
    </div>
  );
}
