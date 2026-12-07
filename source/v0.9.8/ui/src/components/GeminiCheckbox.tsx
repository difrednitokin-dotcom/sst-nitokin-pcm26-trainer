import type {InputHTMLAttributes} from 'react';
import {CheckSquare, Square} from 'lucide-react';

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'type' | 'className' | 'children'>;

/** Gemini's 16px outline selection icons, with a real accessible checkbox. */
export function GeminiCheckbox({checked, disabled, ...props}: Props) {
  return (
    <span className={'gemini-checkbox relative inline-flex w-4 h-4 shrink-0 align-middle items-center justify-center rounded-sm '+(disabled?'opacity-45':'')}>
      <input {...props} type="checkbox" checked={checked} disabled={disabled}
        className="absolute inset-0 w-full h-full m-0 opacity-0 cursor-pointer disabled:cursor-not-allowed" />
      {checked ? (
        <CheckSquare aria-hidden="true" className="w-4 h-4 pointer-events-none text-blue-600 dark:text-blue-400" />
      ) : (
        <Square aria-hidden="true" className="w-4 h-4 pointer-events-none text-slate-500 dark:text-slate-400" />
      )}
    </span>
  );
}
