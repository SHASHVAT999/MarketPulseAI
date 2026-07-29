import { cn } from "@/lib/utils";

interface EmptyStateProps {
  title?: string;
  description?: string;
  className?: string;
}

export function EmptyState({ 
  title = "No updates", 
  description = "Nothing important has changed since your last visit. We'll notify you when something deserves your attention.",
  className 
}: EmptyStateProps) {
  return (
    <div className={cn("rounded-xl border border-dashed border-border/60 bg-muted/20 p-8 text-center flex flex-col items-center justify-center", className)}>
      <p className="text-sm font-medium text-foreground mb-1">{title}</p>
      <p className="text-sm text-muted-foreground max-w-md mx-auto">
        {description}
      </p>
    </div>
  );
}
