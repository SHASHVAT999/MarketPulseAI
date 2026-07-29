import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { TrendingUp, TrendingDown, Minus, ShieldAlert, Sparkles } from "lucide-react";

interface CompanyAssessmentProps {
  assessment: string;
  confidence: number;
  companyName: string;
}

export function CompanyAssessment({ assessment, confidence, companyName }: CompanyAssessmentProps) {
  const isPositive = assessment.toLowerCase().includes("bullish") || assessment.toLowerCase().includes("positive");
  const isNegative = assessment.toLowerCase().includes("bearish") || assessment.toLowerCase().includes("negative");
  const isNeutral = !isPositive && !isNegative;

  return (
    <Card className="relative overflow-hidden bg-foreground text-background border-none shadow-lg">
      <div className="absolute top-0 right-0 p-8 opacity-5 transform translate-x-4 -translate-y-4 pointer-events-none">
        {isPositive ? <TrendingUp className="w-32 h-32" /> : isNegative ? <TrendingDown className="w-32 h-32" /> : <Minus className="w-32 h-32" />}
      </div>
      
      <CardContent className="p-8 md:p-10 relative z-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-8">
        <div className="flex flex-col gap-4 max-w-2xl">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-primary" />
            <span className="text-[10px] font-bold tracking-widest uppercase text-background/70">
              AI Assessment
            </span>
          </div>
          
          <p className="text-2xl md:text-3xl font-medium leading-snug">
            {isPositive && `The AI model maintains a bullish outlook on ${companyName}, driven by recent positive events and market signals.`}
            {isNegative && `The AI model maintains a bearish outlook on ${companyName}, reflecting recent headwinds and negative market signals.`}
            {isNeutral && `The AI model holds a neutral stance on ${companyName}, with mixed signals from recent events balancing the overall outlook.`}
          </p>
        </div>

        <div className="flex flex-col gap-6 md:min-w-[200px] shrink-0 border-l border-background/20 pl-0 md:pl-8 pt-6 md:pt-0 border-t md:border-t-0 w-full md:w-auto">
          <div className="flex flex-col gap-1">
            <span className="text-xs font-medium text-background/60 uppercase tracking-wider">Overall Stance</span>
            <span className={cn(
              "text-2xl font-semibold flex items-center gap-2",
              isPositive ? "text-emerald-400" : isNegative ? "text-red-400" : "text-blue-400"
            )}>
              {assessment}
            </span>
          </div>

          <div className="flex flex-col gap-1">
            <span className="text-xs font-medium text-background/60 uppercase tracking-wider">Confidence Level</span>
            <div className="flex items-center gap-2">
              <span className="text-2xl font-semibold">{Math.round(confidence)}%</span>
              {confidence < 50 && <ShieldAlert className="w-4 h-4 text-amber-400" />}
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
