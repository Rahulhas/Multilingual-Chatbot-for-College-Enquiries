import React from 'react';
import { motion } from 'framer-motion';
import { GraduationCap } from 'lucide-react';
import { ResolvedLanguage } from '../types';
import { UI_COPY } from '../utils/i18n';

interface WelcomeScreenProps {
  uiLanguage: ResolvedLanguage;
}

export const WelcomeScreen: React.FC<WelcomeScreenProps> = ({ uiLanguage }) => {
  const copy = UI_COPY[uiLanguage];

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="flex min-h-full flex-1 flex-col items-center justify-center px-5 py-10 text-center"
    >
      <div className="relative mb-7 flex h-28 w-48 items-center justify-center">
        <div className="assistant-orb-halo absolute inset-0 opacity-80" />
        <div className="assistant-orb relative flex h-[68px] w-[68px] items-center justify-center rounded-full border border-white/20">
          <GraduationCap className="h-6 w-6 text-white/70 drop-shadow-[0_0_8px_rgba(255,255,255,0.65)]" />
        </div>
      </div>

      <p className="mb-3 text-xs font-medium tracking-wide text-slate-400">
        CampusAI · College assistant
      </p>
      <h1 className="max-w-2xl text-xl font-semibold leading-snug tracking-tight text-slate-100 sm:text-2xl">
        {copy.welcomeTitle}
      </h1>
      <p className="mt-3 max-w-xl text-xs leading-relaxed text-slate-500 sm:text-sm">
        {copy.welcomeSubtitle}
      </p>
    </motion.div>
  );
};
