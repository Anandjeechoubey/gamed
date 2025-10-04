"use client";

import { Player, PlayerStatus } from "@/lib/types";
import { Users, Check, Clock, Loader2 } from "lucide-react";

interface PlayerListProps {
  players: Player[];
  hostId: string;
  currentPlayerId?: string;
}

export default function PlayerList({
  players,
  hostId,
  currentPlayerId,
}: PlayerListProps) {
  const getStatusIcon = (status: PlayerStatus) => {
    switch (status) {
      case PlayerStatus.SUBMITTED:
        return <Check className="w-4 h-4 text-green-500" />;
      case PlayerStatus.ACTIVE:
        return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />;
      case PlayerStatus.WAITING:
        return <Clock className="w-4 h-4 text-gray-400" />;
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
      <div className="flex items-center gap-2 mb-4">
        <Users className="w-5 h-5 text-purple-400" />
        <h2 className="text-xl font-bold text-white">Players ({players.length})</h2>
      </div>
      <div className="space-y-3">
        {players.map((player) => (
          <div
            key={player.id}
            className={`flex items-center justify-between p-3 rounded-lg ${
              player.id === currentPlayerId
                ? "bg-purple-900/50 border border-purple-500"
                : "bg-gray-700"
            }`}
          >
            <div className="flex items-center gap-2">
              <span className="text-white font-medium">{player.name}</span>
              {player.id === hostId && (
                <span className="px-2 py-0.5 text-xs bg-yellow-500 text-black rounded-full font-semibold">
                  HOST
                </span>
              )}
              {player.id === currentPlayerId && (
                <span className="px-2 py-0.5 text-xs bg-purple-500 text-white rounded-full font-semibold">
                  YOU
                </span>
              )}
            </div>
            <div>{getStatusIcon(player.status)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
