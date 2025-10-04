"use client";

import { useState } from "react";
import { Prompt, PromptType } from "@/lib/types";
import { Send } from "lucide-react";

interface PromptInputProps {
  prompt: Prompt;
  onSubmit: (response: string) => void;
  disabled: boolean;
}

export default function PromptInput({
  prompt,
  onSubmit,
  disabled,
}: PromptInputProps) {
  const [selectedOption, setSelectedOption] = useState<string>("");
  const [textInput, setTextInput] = useState<string>("");

  const handleSubmit = () => {
    const response = prompt.type === PromptType.MCQ ? selectedOption : textInput;
    if (response.trim()) {
      onSubmit(response);
      setSelectedOption("");
      setTextInput("");
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
      <h3 className="text-lg font-semibold text-white mb-4">{prompt.question}</h3>

      {prompt.type === PromptType.MCQ && prompt.options ? (
        <div className="space-y-3">
          {prompt.options.map((option, index) => (
            <button
              key={index}
              onClick={() => setSelectedOption(option)}
              disabled={disabled}
              className={`w-full text-left p-4 rounded-lg transition-all ${
                selectedOption === option
                  ? "bg-purple-600 text-white border-2 border-purple-400"
                  : "bg-gray-700 text-gray-200 hover:bg-gray-600 border-2 border-transparent"
              } ${disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}`}
            >
              <span className="font-medium">
                {String.fromCharCode(65 + index)}. {option}
              </span>
            </button>
          ))}
          <button
            onClick={handleSubmit}
            disabled={!selectedOption || disabled}
            className="w-full mt-4 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-bold py-3 px-6 rounded-lg flex items-center justify-center gap-2 transition-colors"
          >
            <Send className="w-5 h-5" />
            Submit Choice
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          <textarea
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            disabled={disabled}
            maxLength={prompt.max_length || 200}
            placeholder="Type your response..."
            className="w-full p-4 bg-gray-700 text-white rounded-lg border-2 border-gray-600 focus:border-purple-500 focus:outline-none resize-none h-32"
          />
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-400">
              {textInput.length} / {prompt.max_length || 200}
            </span>
            <button
              onClick={handleSubmit}
              disabled={!textInput.trim() || disabled}
              className="bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-bold py-3 px-6 rounded-lg flex items-center gap-2 transition-colors"
            >
              <Send className="w-5 h-5" />
              Submit Response
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
