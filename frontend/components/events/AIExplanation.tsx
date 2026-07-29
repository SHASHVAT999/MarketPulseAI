import { EventReasoning } from "@/types/events";

export function AIExplanation({ reasoning }: { reasoning: EventReasoning | undefined }) {
  if (!reasoning?.market_interpretation) return null;

  return (
    <div className="flex flex-col gap-3">
      <h2 className="text-lg font-semibold tracking-tight">Why does this matter?</h2>
      <div className="text-base text-muted-foreground leading-relaxed">
        {reasoning.market_interpretation}
      </div>
    </div>
  );
}
