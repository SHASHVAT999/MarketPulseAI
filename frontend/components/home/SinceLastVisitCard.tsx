"use client";

import { ActivityItem, ActivitySummary } from "@/types/home";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import Link from "next/link";
import { Sparkles, ChevronDown, ChevronUp } from "lucide-react";
import { EmptyState } from "./EmptyState";
import { useState } from "react";
import { Button } from "@/components/ui/button";

interface SinceLastVisitCardProps {
  activities: ActivityItem[];
  summary?: ActivitySummary;
}

export function SinceLastVisitCard({ activities, summary }: SinceLastVisitCardProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  if (!activities || activities.length === 0) {
    return <EmptyState title="No new activity" />;
  }

  return (
    <Card className="bg-gradient-to-br from-card to-muted/20 border-border/60 shadow-sm relative overflow-hidden">
      <div className="absolute top-0 right-0 w-64 h-64 bg-primary/5 rounded-full blur-3xl -mr-20 -mt-20 pointer-events-none" />
      <CardHeader className="pb-3 flex flex-row items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-primary" />
          <CardTitle className="text-base m-0">Since your last visit</CardTitle>
        </div>
        <Button 
          variant="ghost" 
          size="sm" 
          onClick={() => setIsExpanded(!isExpanded)}
          className="h-8 text-xs text-muted-foreground hover:text-foreground"
        >
          {isExpanded ? (
            <>
              Hide Details
              <ChevronUp className="w-4 h-4 ml-1" />
            </>
          ) : (
            <>
              View Details
              <ChevronDown className="w-4 h-4 ml-1" />
            </>
          )}
        </Button>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {summary && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="flex flex-col gap-1">
              <span className="text-2xl font-semibold text-foreground">{summary.majorEvents}</span>
              <span className="text-xs text-muted-foreground font-medium uppercase tracking-wider">Major Events</span>
            </div>
            <div className="flex flex-col gap-1">
              <span className="text-2xl font-semibold text-foreground">{summary.holdingsAffected}</span>
              <span className="text-xs text-muted-foreground font-medium uppercase tracking-wider">Holdings Affected</span>
            </div>
            <div className="flex flex-col gap-1">
              <span className="text-2xl font-semibold text-foreground">{summary.predictionsConfirmed}</span>
              <span className="text-xs text-muted-foreground font-medium uppercase tracking-wider">Prediction{summary.predictionsConfirmed !== 1 ? 's' : ''} Confirmed</span>
            </div>
            <div className="flex flex-col gap-1">
              <span className="text-2xl font-semibold text-foreground">{summary.highImpactEvents}</span>
              <span className="text-xs text-muted-foreground font-medium uppercase tracking-wider">New High-Impact Event{summary.highImpactEvents !== 1 ? 's' : ''}</span>
            </div>
          </div>
        )}

        {isExpanded && (
          <div className="pt-4 border-t border-border/50 animate-in slide-in-from-top-2 fade-in duration-200">
            <ul className="space-y-3">
              {activities.map((activity) => (
                <li key={activity.id}>
                  <Link 
                    href={activity.href}
                    className="group flex items-start gap-3 py-1 rounded-md transition-colors hover:text-foreground text-muted-foreground"
                  >
                    <span className="mt-2 w-1.5 h-1.5 rounded-full bg-primary/40 shrink-0 group-hover:bg-primary transition-colors" />
                    <span className="text-sm font-medium leading-relaxed group-hover:text-foreground">
                      {activity.text}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function SinceLastVisitSkeleton() {
  return (
    <Card className="border-border/60 shadow-sm">
      <CardHeader className="pb-3 flex flex-row items-center gap-2">
        <div className="w-5 h-5 rounded-full bg-muted animate-pulse" />
        <div className="h-5 w-40 bg-muted animate-pulse rounded" />
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="flex items-start gap-3">
              <div className="mt-2 w-1.5 h-1.5 rounded-full bg-muted shrink-0" />
              <div className="h-4 w-3/4 bg-muted animate-pulse rounded" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
