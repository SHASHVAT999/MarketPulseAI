import { Badge, badgeVariants } from '@/components/ui/badge';
import { type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';
import React from 'react';

type BadgeProps = React.HTMLAttributes<HTMLSpanElement> & VariantProps<typeof badgeVariants>;

export function StatusChip({ status, className, ...props }: { status: 'active' | 'inactive' | 'pending' } & BadgeProps) {
  const variants = {
    active: 'bg-emerald-500/15 text-emerald-700 hover:bg-emerald-500/25 dark:text-emerald-400',
    inactive: 'bg-slate-500/15 text-slate-700 hover:bg-slate-500/25 dark:text-slate-400',
    pending: 'bg-amber-500/15 text-amber-700 hover:bg-amber-500/25 dark:text-amber-400',
  };

  return (
    <Badge variant="outline" className={cn("border-transparent font-medium", variants[status], className)} {...props}>
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </Badge>
  );
}

export function ConfidenceBadge({ score, className, ...props }: { score: number } & BadgeProps) {
  let colorClass = 'bg-red-500/15 text-red-700 dark:text-red-400';
  if (score >= 80) colorClass = 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-400';
  else if (score >= 50) colorClass = 'bg-amber-500/15 text-amber-700 dark:text-amber-400';

  return (
    <Badge variant="outline" className={cn("border-transparent font-medium", colorClass, className)} {...props}>
      {score}% Confidence
    </Badge>
  );
}

export function PriorityBadge({ level, className, ...props }: { level: 'high' | 'medium' | 'low' } & BadgeProps) {
  const variants = {
    high: 'bg-red-500/15 text-red-700 dark:text-red-400',
    medium: 'bg-amber-500/15 text-amber-700 dark:text-amber-400',
    low: 'bg-blue-500/15 text-blue-700 dark:text-blue-400',
  };

  return (
    <Badge variant="outline" className={cn("border-transparent font-medium", variants[level], className)} {...props}>
      {level.charAt(0).toUpperCase() + level.slice(1)} Priority
    </Badge>
  );
}
