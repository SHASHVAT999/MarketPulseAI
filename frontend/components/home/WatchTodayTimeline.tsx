import { TodayEvent } from "@/types/home";
import { EmptyState } from "../common/empty-state";
import { Calendar } from "lucide-react";
import { cn } from "@/lib/utils";

interface WatchTodayTimelineProps {
  events: TodayEvent[];
}

export function WatchTodayTimeline({ events }: WatchTodayTimelineProps) {
  if (!events || events.length === 0) {
    return (
      <EmptyState 
        icon={Calendar} 
        title="No events scheduled today" 
        description="Check back later or explore the event intelligence feed for past events."
      />
    );
  }

  return (
    <div className="flex flex-col gap-6 pl-2 relative before:absolute before:inset-0 before:ml-[15px] before:h-full before:w-px before:bg-border">
      {events.map((event) => (
        <div key={event.id} className="relative flex items-start gap-5 group">
          
          {/* Timeline Node */}
          <div className="flex items-center justify-center w-3 h-3 mt-1.5 rounded-full border-2 border-background bg-border group-hover:bg-primary group-hover:border-primary/20 shrink-0 z-10 transition-colors" />
          
          {/* Card */}
          <div className="flex-1 bg-card border border-border p-3.5 rounded-lg shadow-sm hover:border-foreground/20 hover:shadow-md transition-all">
            <div className="flex flex-col gap-1.5">
              <div className="flex items-center justify-between gap-4">
                <span className="font-semibold text-sm leading-tight text-foreground">{event.title}</span>
                <span className="text-xs font-semibold text-muted-foreground bg-muted px-2 py-0.5 rounded-md shrink-0">
                  {event.time}
                </span>
              </div>
              
              {event.importance && (
                <div className="flex items-center gap-1.5 mt-1">
                  <span className={cn(
                    "text-[10px] font-bold tracking-widest px-1.5 py-0.5 rounded-sm uppercase",
                    event.importance === 'HIGH' ? 'bg-red-500/10 text-red-500' :
                    event.importance === 'MEDIUM' ? 'bg-amber-500/10 text-amber-500' :
                    'bg-blue-500/10 text-blue-500'
                  )}>
                    {event.importance} Priority
                  </span>
                </div>
              )}
            </div>
          </div>
          
        </div>
      ))}
    </div>
  );
}

export function WatchTodaySkeleton() {
  return (
    <div className="flex flex-col gap-6 pl-2 relative before:absolute before:inset-0 before:ml-[15px] before:h-full before:w-px before:bg-border/50">
      {[1, 2, 3].map(i => (
        <div key={i} className="relative flex items-start gap-5">
          <div className="w-3 h-3 mt-1.5 rounded-full bg-muted z-10" />
          <div className="flex-1 bg-card border border-border/50 p-3.5 rounded-lg">
            <div className="flex justify-between items-center mb-2">
              <div className="h-4 w-1/2 bg-muted animate-pulse rounded" />
              <div className="h-5 w-16 bg-muted animate-pulse rounded-md" />
            </div>
            <div className="h-4 w-20 bg-muted animate-pulse rounded" />
          </div>
        </div>
      ))}
    </div>
  );
}
