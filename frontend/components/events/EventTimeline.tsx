import { Event, EventReasoning } from "@/types/events";
import { formatDateTime } from "@/lib/date-utils";

export function EventTimeline({ event, reasoning }: { event: Event | undefined, reasoning: EventReasoning | undefined }) {
  if (!event) return null;

  const steps = [
    { label: "News Released", time: event.published_at ? new Date(event.published_at) : new Date(), active: true },
    { label: "Ingested", time: new Date(event.created_at), active: true },
    { label: "AI Analysis Completed", time: reasoning ? new Date(reasoning.created_at) : null, active: !!reasoning },
    { label: "Notifications Sent", time: null, active: false },
    { label: "Market Reaction", time: null, active: false },
  ];

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-lg font-semibold tracking-tight">Event Timeline</h2>
      <div className="relative border-l border-border/50 ml-3 flex flex-col gap-6">
        {steps.map((step, i) => (
          <div key={i} className="relative pl-6">
            <div className={`absolute -left-[5px] top-1.5 w-[9px] h-[9px] rounded-full border-2 ${
              step.active ? 'bg-foreground border-foreground' : 'bg-background border-muted-foreground/30'
            }`} />
            <div className="flex flex-col">
              <span className={`text-sm font-medium ${step.active ? 'text-foreground' : 'text-muted-foreground'}`}>
                {step.label}
              </span>
              {step.time && (
                <span className="text-xs text-muted-foreground mt-0.5">
                  {formatDateTime(step.time)}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
