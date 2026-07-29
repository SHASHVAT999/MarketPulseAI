import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div className="min-h-screen bg-background pb-12">
      {/* Hero Skeleton */}
      <div className="border-b border-border/50 bg-card/30">
        <div className="max-w-4xl mx-auto px-4 sm:px-8 py-10 md:py-16 flex flex-col gap-6">
          <div className="flex flex-wrap items-center gap-3">
            <Skeleton className="h-6 w-24" />
            <Skeleton className="h-6 w-32" />
          </div>
          <Skeleton className="h-10 md:h-14 w-3/4" />
          <div className="flex items-center gap-4 mt-2">
            <Skeleton className="h-5 w-20" />
            <Skeleton className="h-5 w-24" />
          </div>
        </div>
      </div>

      <main className="max-w-4xl mx-auto px-4 sm:px-8 py-12 flex flex-col gap-12">
        {/* Snapshot Skeleton */}
        <div className="space-y-4">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-[200px] w-full rounded-xl" />
        </div>

        {/* Explanation Skeleton */}
        <div className="space-y-4">
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-[90%]" />
          <Skeleton className="h-4 w-[95%]" />
        </div>

        {/* Takeaway Skeleton */}
        <Skeleton className="h-24 w-full rounded-xl" />

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <Skeleton className="h-64 w-full rounded-xl" />
          <Skeleton className="h-64 w-full rounded-xl" />
        </div>
      </main>
    </div>
  );
}
