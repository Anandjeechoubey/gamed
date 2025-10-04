"use client";

import { Scroll } from "lucide-react";

interface NarrationDisplayProps {
  narration: string;
  turnNumber: number;
}

export default function NarrationDisplay({
  narration,
  turnNumber,
}: NarrationDisplayProps) {
  return (
    <div className="bg-gradient-to-br from-amber-900 to-amber-950 rounded-lg p-6 shadow-2xl border-2 border-amber-700">
      <div className="flex items-center gap-2 mb-4">
        <Scroll className="w-6 h-6 text-amber-400" />
        <h2 className="text-xl font-bold text-amber-200">
          Turn {turnNumber} - The Dungeon Master Speaks
        </h2>
      </div>
      <div className="bg-black/20 rounded-lg p-6 backdrop-blur-sm">
        <p className="text-amber-100 text-lg leading-relaxed whitespace-pre-wrap font-serif">
          {narration}
        </p>
      </div>
    </div>
  );
}
