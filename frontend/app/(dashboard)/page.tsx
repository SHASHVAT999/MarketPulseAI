"use client";

import { useEffect, useState } from "react";
import { fetchMockHomeData } from "@/lib/mock-data";
import { HomeData, Priority } from "@/types/home";
import { useHomeData } from "@/hooks/useHomeData";
import { formatTime } from "@/lib/date-utils";

import { HomeHeader } from "@/components/home/HomeHeader";
import { SectionContainer } from "@/components/home/SectionContainer";
import { SectionHeader } from "@/components/home/SectionHeader";
import { SinceLastVisitCard, SinceLastVisitSkeleton } from "@/components/home/SinceLastVisitCard";
import { BiggestStoryCard, BiggestStorySkeleton } from "@/components/home/BiggestStoryCard";
import { AttentionCard, AttentionCardSkeleton } from "@/components/home/AttentionCard";
import { MarketSnapshotCard, MarketSnapshotSkeleton } from "@/components/home/MarketSnapshotCard";
import { MyMarketSection, MyMarketSkeleton } from "@/components/home/MyMarketSection";
import { MarketIntelSection, MarketIntelSkeleton } from "@/components/home/MarketIntelCard";
import { WatchTodayTimeline, WatchTodaySkeleton } from "@/components/home/WatchTodayTimeline";

export default function HomePage() {
  const [data, setData] = useState<HomeData | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const { data: realEventsData, isLoading: isRealEventsLoading } = useHomeData();

  const todayEvents = realEventsData?.items?.slice(0, 5).map((e, index) => ({
    id: e.uuid,
    time: e.published_at ? formatTime(e.published_at) : "Just now",
    title: e.title,
    importance: (index === 0 ? "HIGH" : "MEDIUM") as Priority,
  })) || [];

  const marketIntel = realEventsData?.items?.slice(0, 4).map(e => ({
    id: e.uuid,
    title: e.title,
    summary: e.summary || "No summary available",
    href: `/events/${e.id}`
  })) || [];

  useEffect(() => {
    async function loadData() {
      try {
        const homeData = await fetchMockHomeData();
        setData(homeData);
      } catch (error) {
        console.error("Failed to load home data", error);
      } finally {
        setIsLoading(false);
      }
    }
    loadData();
  }, []);

  return (
    <div className="min-h-screen bg-background pb-12">
      <HomeHeader />
      
      <main className="max-w-5xl mx-auto pt-6 px-4 sm:px-8 flex flex-col gap-10">
        
        {/* 1. Since Your Last Visit */}
        <SectionContainer delay={0.1}>
          {isLoading ? (
            <SinceLastVisitSkeleton />
          ) : (
            <SinceLastVisitCard activities={data?.activities || []} summary={data?.activitySummary} />
          )}
        </SectionContainer>

        {/* 2. Today's Biggest Story */}
        <SectionContainer delay={0.15}>
          <SectionHeader title="Today's Biggest Story" />
          {isLoading ? (
            <BiggestStorySkeleton />
          ) : (
            data?.biggestStory && <BiggestStoryCard story={data.biggestStory} />
          )}
        </SectionContainer>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-8">
          
          {/* Main Column (Left/Top) */}
          <div className="lg:col-span-8 flex flex-col gap-10">
            
            {/* 3. Immediate Attention */}
            <SectionContainer delay={0.2}>
              <SectionHeader title="Immediate Attention" />
              <div className="flex flex-col gap-4">
                {isLoading ? (
                  <>
                    <AttentionCardSkeleton />
                    <AttentionCardSkeleton />
                  </>
                ) : (
                  data?.attentionEvents.map(event => (
                    <AttentionCard key={event.id} event={event} />
                  ))
                )}
              </div>
            </SectionContainer>

            {/* 4. Market Snapshot */}
            <SectionContainer delay={0.3}>
              <SectionHeader title="Market Snapshot" />
              {isLoading ? (
                <MarketSnapshotSkeleton />
              ) : (
                <MarketSnapshotCard snapshot={data?.marketSnapshot || null} />
              )}
            </SectionContainer>

            {/* 5. My Market */}
            <SectionContainer delay={0.4}>
              <SectionHeader title="My Market" />
              {isLoading ? (
                <MyMarketSkeleton />
              ) : (
                <MyMarketSection companies={data?.myMarket || []} />
              )}
            </SectionContainer>
          </div>

          {/* Sidebar Column (Right/Bottom) */}
          <div className="lg:col-span-4 flex flex-col gap-10">
            
            {/* 6. Market Intelligence */}
            <SectionContainer delay={0.5}>
              <SectionHeader 
                title="Market Intelligence" 
                action={{ label: "View All", href: "/intelligence" }} 
              />
              {isRealEventsLoading ? (
                <MarketIntelSkeleton />
              ) : (
                <MarketIntelSection events={marketIntel} />
              )}
            </SectionContainer>

            {/* 7. Watch Today */}
            <SectionContainer delay={0.6}>
              <SectionHeader title="Watch Today" />
              <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
                {isRealEventsLoading ? (
                  <WatchTodaySkeleton />
                ) : (
                  <WatchTodayTimeline events={todayEvents} />
                )}
              </div>
            </SectionContainer>

          </div>
        </div>
      </main>
    </div>
  );
}
