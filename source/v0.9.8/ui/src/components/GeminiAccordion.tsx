import React, { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';

interface AccordionProps {
  title: string;
  icon?: React.ReactNode;
  badge?: string;
  defaultOpen?: boolean;
  rightContent?: React.ReactNode;
  highlighted?: boolean;
  children: React.ReactNode;
}

export const Accordion: React.FC<AccordionProps> = ({
  title,
  icon,
  badge,
  defaultOpen = false,
  rightContent,
  highlighted = false,
  children,
}) => {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  return (
    <div
      className={`rounded-xl border transition-colors ${
        highlighted
          ? 'border-blue-500/60 liquid-glass-card'
          : 'border-white/70 dark:border-white/[0.1] liquid-glass-card'
      }`}
    >
      <button
        type="button"
        aria-expanded={isOpen}
        onClick={() => setIsOpen((prev) => !prev)}
        className="w-full flex items-center justify-between gap-2 px-3 py-2 text-left rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
      >
        <div className="flex items-center gap-2 min-w-0">
          {icon && <span className="text-blue-600 dark:text-blue-400 shrink-0">{icon}</span>}
          <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
            {title}
          </span>
          {badge && (
            <span className="text-[11px] font-medium text-blue-600 dark:text-blue-400 shrink-0">
              {badge}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {rightContent}
          {isOpen ? (
            <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
          ) : (
            <ChevronRight className="w-3.5 h-3.5 text-slate-400" />
          )}
        </div>
      </button>

      {isOpen && (
        <div className="px-3 pb-3 pt-1.5 border-t border-slate-200/60 dark:border-white/[0.08]">
          {children}
        </div>
      )}
    </div>
  );
};
