import React from 'react';
import { motion } from 'framer-motion';
import { BookOpen, GraduationCap, Globe, Sparkles } from 'lucide-react';
import { ResolvedLanguage } from '../types';
import { UI_COPY } from '../utils/i18n';

interface WelcomeScreenProps {
  uiLanguage: ResolvedLanguage;
  onSelectPrompt: (prompt: string) => void;
}

export const WelcomeScreen: React.FC<WelcomeScreenProps> = ({ uiLanguage, onSelectPrompt }) => {
  const copy = UI_COPY[uiLanguage];

  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="mx-auto flex max-w-3xl flex-col items-center justify-center px-4 py-10 text-center"
    >
      <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl cosmic-gradient shadow-glow">
        <GraduationCap className="h-7 w-7 text-white" />
      </div>

      <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-cyan-400/25 bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-300">
        <Sparkles className="h-3.5 w-3.5" />
        24/7 Multilingual College Assistant
      </div>

      <h1 className="mb-3 text-2xl sm:text-3xl font-bold tracking-tight text-white">
        {copy.welcomeTitle}
      </h1>

      <p className="mb-6 max-w-xl text-sm leading-relaxed text-slate-400">{copy.welcomeSubtitle}</p>

      <div className="mb-8 flex flex-wrap items-center justify-center gap-2 text-xs text-slate-300">
        <span className="inline-flex items-center gap-1.5 rounded-full glass-card px-3 py-1.5">
          <BookOpen className="h-3.5 w-3.5 text-indigo-400" />
          ChromaDB Document RAG
        </span>
        <span className="inline-flex items-center gap-1.5 rounded-full glass-card px-3 py-1.5">
          <Globe className="h-3.5 w-3.5 text-cyan-400" />
          {copy.searchFeatureLabel}
        </span>
      </div>

      <div className="grid w-full gap-3 sm:grid-cols-2 text-left">
        {copy.starterPrompts.map((item, idx) => (
          <motion.button
            key={item.id}
            type="button"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.08 * idx }}
            onClick={() => onSelectPrompt(item.prompt)}
            className="group rounded-2xl glass-card p-4 transition hover:border-indigo-400/40 hover:bg-white/[0.06]"
          >
            <span className="mb-1.5 inline-block text-[11px] font-semibold uppercase tracking-wider text-cyan-400">
              {item.category}
            </span>
            <p className="text-sm font-medium text-slate-100 group-hover:text-white">{item.title}</p>
            <p className="mt-1 text-xs text-slate-400 line-clamp-2">{item.prompt}</p>
          </motion.button>
        ))}
      </div>
    </motion.div>
  );
};
