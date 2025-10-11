"use client";

import { Player, PlayerStatus } from "@/lib/types";
import { Users, Check, Clock, Loader2, User } from "lucide-react";
import { useState } from "react";
import Image from "next/image";

interface Character {
  id: string;
  name: string;
  description: string;
  attributes?: Record<string, unknown>;
  backstory?: string;
}

interface PlayerListProps {
  players: Player[];
  hostId: string;
  currentPlayerId?: string;
  availableCharacters?: Character[];
  characterSelections?: Record<string, string>;
  characterAvatars?: Record<string, string>;  // characterId -> avatar URL
}

export default function PlayerList({
  players,
  hostId,
  currentPlayerId,
  availableCharacters = [],
  characterSelections = {},
  characterAvatars = {},
}: PlayerListProps) {
  const [viewingPlayerId, setViewingPlayerId] = useState<string | null>(null);

  const getStatusIcon = (status: PlayerStatus) => {
    switch (status) {
      case PlayerStatus.SUBMITTED:
        return <Check className="w-4 h-4 text-green-500" />;
      case PlayerStatus.ACTIVE:
        return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />;
      case PlayerStatus.READY:
        return <Check className="w-4 h-4 text-green-500" />;
      case PlayerStatus.CHARACTER_SELECTION:
        return <User className="w-4 h-4 text-yellow-500" />;
      case PlayerStatus.WAITING:
        return <Clock className="w-4 h-4 text-gray-400" />;
    }
  };

  const getPlayerCharacter = (playerId: string) => {
    const characterId = characterSelections[playerId];
    if (!characterId) return null;
    return availableCharacters.find(c => c.id === characterId);
  };

  const handlePlayerClick = (playerId: string) => {
    const character = getPlayerCharacter(playerId);
    if (character) {
      setViewingPlayerId(viewingPlayerId === playerId ? null : playerId);
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
      <div className="flex items-center gap-2 mb-4">
        <Users className="w-5 h-5 text-purple-400" />
        <h2 className="text-xl font-bold text-white">Players ({players.length})</h2>
      </div>
      <div className="space-y-3">
        {players.map((player) => {
          const character = getPlayerCharacter(player.id);
          const isViewing = viewingPlayerId === player.id;
          
          return (
            <div key={player.id}>
              <div
                onClick={() => handlePlayerClick(player.id)}
                className={`flex items-center justify-between p-3 rounded-lg transition-all ${
                  player.id === currentPlayerId
                    ? "bg-purple-900/50 border border-purple-500"
                    : "bg-gray-700"
                } ${character ? "cursor-pointer hover:bg-gray-600" : ""}`}
              >
                <div className="flex items-center gap-3 flex-1">
                  {/* Character Avatar */}
                  {character && characterAvatars[character.id] && (
                    <Image 
                      src={characterAvatars[character.id]} 
                      alt={character.name}
                      width={40}
                      height={40}
                      className="w-10 h-10 rounded-full object-cover border-2 border-purple-500"
                    />
                  )}
                  {character && !characterAvatars[character.id] && (
                    <div className="w-10 h-10 rounded-full bg-gray-600 flex items-center justify-center border-2 border-gray-500">
                      <Loader2 className="w-5 h-5 text-gray-400 animate-spin" />
                    </div>
                  )}
                  
                  <div className="flex flex-col gap-1">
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
                    {character && (
                      <span className="text-xs text-gray-400">
                        {character.name}
                      </span>
                    )}
                  </div>
                </div>
                <div className="flex-shrink-0">{getStatusIcon(player.status)}</div>
              </div>
              
              {/* Character Details Panel */}
              {isViewing && character && (
                <div className="mt-2 p-4 bg-gray-900 rounded-lg border border-purple-500">
                  <div className="flex items-start gap-4 mb-3">
                    {characterAvatars[character.id] && (
                      <Image 
                        src={characterAvatars[character.id]} 
                        alt={character.name}
                        width={80}
                        height={80}
                        className="w-20 h-20 rounded-lg object-cover border-2 border-purple-500"
                      />
                    )}
                    <div className="flex-1">
                      <h4 className="text-lg font-bold text-white mb-2">{character.name}</h4>
                      <p className="text-sm text-gray-300">{character.description}</p>
                    </div>
                  </div>
                  <div className="space-y-1 text-xs">
                    <p className="text-purple-400">
                      <strong>Class:</strong> {(character.attributes?.class as string) || "Unknown"}
                    </p>
                    <p className="text-blue-400">
                      <strong>Specialty:</strong> {(character.attributes?.specialty as string) || "Unknown"}
                    </p>
                    {character.backstory && (
                      <p className="text-gray-400 italic mt-2">{character.backstory}</p>
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
