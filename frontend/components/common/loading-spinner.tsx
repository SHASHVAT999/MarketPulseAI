import { Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

export function LoadingSpinner({ className, size = 'default' }: { className?: string, size?: 'sm' | 'default' | 'lg' | 'xl' }) {
  const sizeClasses = {
    sm: 'w-4 h-4 border-[1.5px]',
    default: 'w-6 h-6 border-2',
    lg: 'w-8 h-8 border-2',
    xl: 'w-12 h-12 border-[3px]',
  };

  return (
    <div className="flex items-center justify-center">
      <Loader2 className={cn("animate-spin text-primary", sizeClasses[size], className)} />
    </div>
  );
}
