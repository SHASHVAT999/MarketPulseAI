import { EventReasoning } from "@/types/events";
import { Lightbulb } from "lucide-react";

export function BiggestTakeaway({ reasoning }: { reasoning: EventReasoning | undefined }) {
  const takeaway = reasoning?.biggest_takeaway || reasoning?.summary;
  if (!takeaway) return null;

  return (
    <div className="relative overflow-hidden bg-foreground text-background p-6 md:p-8 rounded-xl shadow-lg group cursor-pointer transition-transform hover:scale-[1.01]">
      <div className="absolute top-0 right-0 p-8 opacity-10 transform translate-x-4 -translate-y-4">
        <Lightbulb className="w-32 h-32" />
      </div>
      <div className="relative z-10 flex flex-col gap-3 max-w-[90%]">
        <span className="text-[10px] font-bold tracking-widest uppercase text-background/70">
          Biggest Takeaway
        </span>
        <p className="text-xl md:text-2xl font-medium leading-snug">
          {takeaway}
        </p>
      </div>
    </div>
  );
}
