import React from 'react';

export interface ProgressMessage {
  type: 'status' | 'sub_query' | 'results' | 'error';
  message: string;
  timestamp: number;
}

interface ProgressIndicatorProps {
  messages: ProgressMessage[];
}

export const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({ messages }) => {
  if (messages.length === 0) return null;

  return (
    <div className="progress-indicator bg-gray-50 rounded-lg p-4 border border-gray-200 mb-4 animate-fade-in">
      {messages.map((msg, index) => (
        <div 
          key={index} 
          className={`
            progress-line text-sm mb-1 transition-all duration-300
            ${msg.type === 'status' ? 'text-ruta-verde-oscuro font-semibold' : ''}
            ${msg.type === 'sub_query' ? 'text-gray-600 ml-4 italic' : ''}
            ${msg.type === 'results' ? 'text-gray-500 text-xs ml-4' : ''}
            ${msg.type === 'error' ? 'text-red-500 font-bold' : ''}
          `}
        >
          {msg.type === 'status' && <span className="mr-2 inline-block animate-pulse">⏳</span>}
          {msg.type === 'sub_query' && <span className="mr-2">↳</span>}
          {msg.type === 'results' && <span className="mr-2">✓</span>}
          {msg.type === 'error' && <span className="mr-2">❌</span>}
          {msg.message}
        </div>
      ))}
      <div className="h-1 w-full bg-gray-200 rounded mt-2 overflow-hidden">
        <div className="h-full bg-ruta-verde-claro animate-progress-indeterminate"></div>
      </div>
    </div>
  );
};
