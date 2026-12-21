import React, { useState } from 'react';
import {
  BookOpen,
  Calendar,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Globe,
  Share2,
  ShieldCheck,
} from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { SourceCategory, SourceCitation } from '../types';

interface SourceCitationsProps {
  sources: SourceCitation[];
}

const CATEGORY_META: Record<
  SourceCategory,
  { label: string; badgeClass: string; icon: React.ReactNode }
> = {
  college_doc: {
    label: 'College Doc',
    badgeClass: 'bg-indigo-500/15 text-indigo-300 border-indigo-400/30',
    icon: <BookOpen className="h-3 w-3" />,
  },
  official_web: {
    label: 'Official Site',
    badgeClass: 'bg-emerald-500/15 text-emerald-300 border-emerald-400/30',
    icon: <ShieldCheck className="h-3 w-3" />,
  },
  web: {
    label: 'Web',
    badgeClass: 'bg-cyan-500/15 text-cyan-300 border-cyan-400/30',
    icon: <Globe className="h-3 w-3" />,
  },
  social: {
    label: 'Social Post',
    badgeClass: 'bg-amber-500/15 text-amber-300 border-amber-400/30',
    icon: <Share2 className="h-3 w-3" />,
  },
};

export const SourceCitations: React.FC<SourceCitationsProps> = ({ sources }) => {
  const [expanded, setExpanded] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-3 pt-3 border-t border-white/10">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
          Sources ({sources.length})
        </span>

        {sources.map((src, index) => {
          const meta = CATEGORY_META[src.category] ?? CATEGORY_META.web;
          const chipContent = (
            <>
              <span className="text-slate-400">[{index + 1}]</span>
              {meta.icon}
              <span className="max-w-[180px] truncate">{src.title}</span>
              {src.url && <ExternalLink className="h-3 w-3 opacity-70" />}
            </>
          );

          if (src.url) {
            return (
              <a
                key={src.id}
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs transition hover:brightness-125 ${meta.badgeClass}`}
              >
                {chipContent}
              </a>
            );
          }

          return (
            <button
              key={src.id}
              type="button"
              onClick={() => setExpanded((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs transition hover:brightness-125 ${meta.badgeClass}`}
            >
              {chipContent}
            </button>
          );
        })}

        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          className="ml-auto inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs text-slate-400 hover:bg-white/5 hover:text-slate-200 transition"
        >
          {expanded ? 'Hide details' : 'Details'}
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
      </div>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
              {sources.map((src, index) => {
                const meta = CATEGORY_META[src.category] ?? CATEGORY_META.web;
                return (
                  <div
                    key={src.id}
                    className="rounded-xl bg-midnight-950/75 border border-white/10 p-3 text-xs space-y-1.5"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-medium text-slate-200">
                        [{index + 1}] {src.title}
                      </span>
                      <span
                        className={`shrink-0 inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] ${meta.badgeClass}`}
                      >
                        {meta.label}
                      </span>
                    </div>

                    {src.snippet && (
                      <p className="text-slate-400 line-clamp-2 leading-relaxed">{src.snippet}</p>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-slate-500">
                      {src.publishedDate && (
                        <span className="inline-flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          {src.publishedDate}
                        </span>
                      )}
                      {src.url && (
                        <a
                          href={src.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-cyan-400 hover:text-cyan-300"
                        >
                          Open source
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
