import { Event } from "@/types/events";
import { Link2 } from "lucide-react";

export function EventSources({ event }: { event: Event | undefined }) {
  if (!event) return null;

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <Link2 className="w-4 h-4 text-muted-foreground" />
        <h2 className="text-sm font-semibold tracking-tight text-muted-foreground uppercase">Sources</h2>
      </div>
      <div className="flex flex-wrap gap-2">
        {event.link ? (
          <a 
            href={event.link} 
            target="_blank" 
            rel="noopener noreferrer"
            className="text-xs font-medium bg-secondary text-secondary-foreground hover:bg-secondary/80 px-3 py-1.5 rounded-full transition-colors flex items-center gap-1.5"
          >
            {event.source}
          </a>
        ) : (
          <span className="text-xs font-medium bg-secondary text-secondary-foreground px-3 py-1.5 rounded-full">
            {event.source}
          </span>
        )}
      </div>
    </div>
  );
}
