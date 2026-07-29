import { EventReasoning } from "@/types/events";
import { Eye } from "lucide-react";

export function ThingsToWatch({ reasoning }: { reasoning: EventReasoning | undefined }) {
  // Try to use uncertainties or risks as proxies for "Things to watch"
  const items = reasoning?.uncertainties || reasoning?.risks?.map(r => r.title || r.description || "") || [];

  if (items.length === 0) return null;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <Eye className="w-5 h-5 text-muted-foreground" />
        <h2 className="text-lg font-semibold tracking-tight">Things to Watch</h2>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {items.map((item, idx) => (
          <div key={idx} className="flex items-start gap-3 p-4 rounded-lg bg-card/50 border border-border shadow-sm">
            <div className="w-1.5 h-1.5 rounded-full bg-foreground mt-1.5 shrink-0" />
            <span className="text-sm font-medium text-foreground">{item}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
