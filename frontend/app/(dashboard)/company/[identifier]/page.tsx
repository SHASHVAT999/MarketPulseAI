"use client";

import { useCompanyIntelligence } from "@/hooks/useCompanyIntelligence";
import { useParams } from "next/navigation";
import { Loader2, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";

import { CompanyHero } from "@/components/company/CompanyHero";
import { CompanyAssessment } from "@/components/company/CompanyAssessment";
import { ActiveDrivers } from "@/components/company/ActiveDrivers";
import { ActiveEvents } from "@/components/company/ActiveEvents";
import { ThingsToWatch } from "@/components/company/ThingsToWatch";
import { RelatedSectors } from "@/components/company/RelatedSectors";

export default function CompanyIntelligencePage() {
  const params = useParams();
  const identifier = params.identifier as string;

  const { data: intelligence, isLoading, isError, error, refetch } = useCompanyIntelligence(identifier);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center p-8 gap-4">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
        <p className="text-muted-foreground font-medium animate-pulse">Loading company intelligence...</p>
      </div>
    );
  }

  if (isError || !intelligence) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center p-8 gap-4 text-center">
        <div className="w-16 h-16 bg-destructive/10 text-destructive flex items-center justify-center rounded-full mb-2">
          <AlertCircle className="w-8 h-8" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight">Failed to load intelligence</h2>
        <p className="text-muted-foreground max-w-md">
          We couldn&apos;t fetch the company intelligence profile. It may not exist or our services are temporarily down.
        </p>
        <p className="text-xs text-muted-foreground bg-muted p-2 rounded max-w-md truncate">
          {(error as Error)?.message || "Unknown error"}
        </p>
        <Button onClick={() => refetch()} variant="outline" className="mt-4">
          Try Again
        </Button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background pb-16">
      <CompanyHero 
        company={intelligence.company} 
        latestUpdate={intelligence.latest_update} 
      />
      
      <main className="max-w-4xl mx-auto px-4 sm:px-8 py-10 flex flex-col gap-12 md:gap-16">
        
        {/* Core AI Assessment */}
        <section>
          <CompanyAssessment 
            assessment={intelligence.overall_assessment} 
            confidence={intelligence.confidence} 
            companyName={intelligence.company.name}
          />
        </section>

        {/* Active Drivers */}
        <section>
          <ActiveDrivers 
            positiveDrivers={intelligence.positive_drivers}
            negativeDrivers={intelligence.negative_drivers}
          />
        </section>
        
        <hr className="border-border/50" />

        {/* Active Events */}
        <section>
          <ActiveEvents events={intelligence.active_events} />
        </section>

        <hr className="border-border/50" />

        {/* Context & Monitoring */}
        <section className="grid grid-cols-1 md:grid-cols-2 gap-12">
          <ThingsToWatch items={intelligence.things_to_watch} />
          <RelatedSectors sectors={intelligence.affected_sectors} />
        </section>

      </main>
    </div>
  );
}
