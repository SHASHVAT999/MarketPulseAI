import { Event, EventReasoning } from "@/types/events";
import { cn } from "@/lib/utils";
import { formatDateTime } from "@/lib/date-utils";
import { CheckCircle2, CircleDashed, AlertCircle } from "lucide-react";

interface EventHeroProps {
  event: Event | undefined;
  reasoning: EventReasoning | undefined;
}

export function EventHero({ event, reasoning }: EventHeroProps) {
  if (!event) return null;

  // Derive priority/validation from data or fallback
  const priority = reasoning?.priority || "HIGH";
  const confidence = reasoning?.confidence ? reasoning.confidence : 85;
  const isPending = !reasoning;

  const publishedTime = event.published_at 
    ? formatDateTime(event.published_at)
    : "Recently";

  return (
    <div className="border-b border-border bg-card/30">
      <div className="max-w-4xl mx-auto px-4 sm:px-8 py-10 md:py-16 flex flex-col gap-6">
        {/* Top Badges */}
        <div className="flex flex-wrap items-center gap-3">
          <span className={cn(
            "text-[10px] font-bold tracking-wider px-2 py-0.5 rounded-sm uppercase",
            priority === 'HIGH' ? 'bg-red-500/10 text-red-500' :
            priority === 'MEDIUM' ? 'bg-amber-500/10 text-amber-500' :
            'bg-blue-500/10 text-blue-500'
          )}>
            {priority} Priority
          </span>
          <span className="text-xs text-muted-foreground font-medium">
            {event.source} • {publishedTime}
          </span>
          {event.category && (
            <span className="text-xs text-muted-foreground font-medium border border-border px-2 py-0.5 rounded-sm">
              {event.category}
            </span>
          )}
        </div>

        {/* Title */}
        <h1 className="text-3xl md:text-5xl font-semibold tracking-tight text-foreground leading-tight md:leading-[1.1]">
          {event.title}
        </h1>

        {/* Status Row */}
        <div className="flex items-center gap-4 mt-2">
          <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-500 bg-emerald-500/10 px-2.5 py-1 rounded-sm">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>{confidence}% Confidence</span>
          </div>

          <div className={cn(
            "flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-sm border",
            isPending 
              ? "bg-amber-500/10 text-amber-500 border-amber-500/20" 
              : "bg-blue-500/10 text-blue-500 border-blue-500/20"
          )}>
            {isPending ? (
              <CircleDashed className="w-3.5 h-3.5 animate-spin-slow" />
            ) : (
              <AlertCircle className="w-3.5 h-3.5" />
            )}
            <span>{isPending ? "AI Processing..." : "Fully Analyzed"}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
