"use client";

import { useEventIntelligence } from "@/hooks/useEventIntelligence";
import { useParams } from "next/navigation";
import Loading from "./loading";
import Error from "./error";

// Sub-components
import { EventHero } from "@/components/events/EventHero";
import { MarketSnapshot } from "@/components/events/MarketSnapshot";
import { AIExplanation } from "@/components/events/AIExplanation";
import { BiggestTakeaway } from "@/components/events/BiggestTakeaway";
import { CompaniesImpact } from "@/components/events/CompaniesImpact";
import { HistoricalAnalogues } from "@/components/events/HistoricalAnalogues";
import { MarketValidation } from "@/components/events/MarketValidation";
import { EventTimeline } from "@/components/events/EventTimeline";
import { ThingsToWatch } from "@/components/events/ThingsToWatch";
import { EventSources } from "@/components/events/EventSources";

export default function EventIntelligencePage() {
  const params = useParams();
  const eventId = params.id as string;

  const { event, intelligence, reasoning, isLoading, isError, error, refetchAll } = useEventIntelligence(eventId);

  if (isLoading) return <Loading />;
  
  if (isError) return <Error error={error as Error} reset={refetchAll} />;

  return (
    <div className="min-h-screen bg-background pb-16">
      <EventHero event={event} reasoning={reasoning} />
      
      <main className="max-w-4xl mx-auto px-4 sm:px-8 py-10 flex flex-col gap-12 md:gap-16">
        
        {/* What Happened & Expected Impact */}
        <section className="flex flex-col gap-10">
          {reasoning?.summary && (
            <BiggestTakeaway reasoning={reasoning} />
          )}
          
          <MarketSnapshot intelligence={intelligence} reasoning={reasoning} />
          
          <CompaniesImpact intelligence={intelligence} reasoning={reasoning} />
        </section>

        <hr className="border-border/50" />

        {/* Why It Matters */}
        <section className="flex flex-col gap-12">
          {reasoning?.market_interpretation && (
            <AIExplanation reasoning={reasoning} />
          )}
          <HistoricalAnalogues reasoning={reasoning} />
        </section>

        <hr className="border-border/50" />

        {/* What To Monitor Next */}
        <section className="grid grid-cols-1 md:grid-cols-2 gap-12">
          <div className="flex flex-col gap-12">
            <ThingsToWatch reasoning={reasoning} />
            <MarketValidation />
          </div>
          <div className="flex flex-col gap-12">
            <EventTimeline event={event} reasoning={reasoning} />
            <EventSources event={event} />
          </div>
        </section>

      </main>
    </div>
  );
}
