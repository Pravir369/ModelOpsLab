'use client';

import * as Toast from '@radix-ui/react-toast';
import { createContext, useContext, useState, useCallback, ReactNode } from 'react';
import { CheckCircle2, XCircle, AlertTriangle, Info, X } from 'lucide-react';

type ToastType = 'success' | 'error' | 'warning' | 'info';

interface ToastMessage {
  id: string;
  type: ToastType;
  title: string;
  description?: string;
}

interface ToastContextValue {
  toast: (type: ToastType, title: string, description?: string) => void;
}

const ToastContext = createContext<ToastContextValue>({
  toast: () => {},
});

export const useToast = () => useContext(ToastContext);

const icons: Record<ToastType, typeof CheckCircle2> = {
  success: CheckCircle2,
  error: XCircle,
  warning: AlertTriangle,
  info: Info,
};

const styles: Record<ToastType, string> = {
  success: 'border-emerald-500/30 bg-emerald-500/10',
  error: 'border-red-500/30 bg-red-500/10',
  warning: 'border-amber-500/30 bg-amber-500/10',
  info: 'border-blue-500/30 bg-blue-500/10',
};

const iconColors: Record<ToastType, string> = {
  success: 'text-emerald-400',
  error: 'text-red-400',
  warning: 'text-amber-400',
  info: 'text-blue-400',
};

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const addToast = useCallback((type: ToastType, title: string, description?: string) => {
    const id = Math.random().toString(36).slice(2);
    setToasts((prev) => [...prev, { id, type, title, description }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 5000);
  }, []);

  return (
    <ToastContext.Provider value={{ toast: addToast }}>
      <Toast.Provider swipeDirection="right">
        {children}
        {toasts.map((t) => {
          const Icon = icons[t.type];
          return (
            <Toast.Root
              key={t.id}
              className={`
                border rounded-xl p-4 shadow-2xl backdrop-blur-sm
                bg-slate-900 ${styles[t.type]}
                data-[state=open]:animate-in data-[state=open]:slide-in-from-right
                data-[state=closed]:animate-out data-[state=closed]:fade-out
              `}
              open
              onOpenChange={(open) => {
                if (!open) setToasts((prev) => prev.filter((x) => x.id !== t.id));
              }}
            >
              <div className="flex items-start gap-3">
                <Icon className={`w-5 h-5 mt-0.5 flex-shrink-0 ${iconColors[t.type]}`} />
                <div className="flex-1 min-w-0">
                  <Toast.Title className="text-sm font-semibold text-white">
                    {t.title}
                  </Toast.Title>
                  {t.description && (
                    <Toast.Description className="text-xs text-slate-400 mt-1">
                      {t.description}
                    </Toast.Description>
                  )}
                </div>
                <Toast.Close className="text-slate-500 hover:text-slate-300 transition-colors">
                  <X className="w-4 h-4" />
                </Toast.Close>
              </div>
            </Toast.Root>
          );
        })}
        <Toast.Viewport className="fixed bottom-4 right-4 flex flex-col gap-2 w-96 max-w-[calc(100vw-2rem)] z-50" />
      </Toast.Provider>
    </ToastContext.Provider>
  );
}
