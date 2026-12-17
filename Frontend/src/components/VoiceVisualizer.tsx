import React from 'react';
import { motion } from 'framer-motion';

interface VoiceVisualizerProps {
  levels: number[];
  isActive: boolean;
}

export const VoiceVisualizer: React.FC<VoiceVisualizerProps> = ({ levels, isActive }) => {
  if (!isActive) return null;

  return (
    <div className="flex items-center gap-1 px-2 py-1" aria-label="Listening audio visualizer">
      {levels.map((level, index) => (
        <motion.span
          key={index}
          animate={{ scaleY: level }}
          transition={{ duration: 0.12 }}
          className="h-5 w-1 origin-center rounded-full bg-gradient-to-t from-indigo-400 to-cyan-300"
        />
      ))}
    </div>
  );
};
