import Link from 'next/link';

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2 group">
      <div className="w-8 h-8 rounded-md bg-primary flex items-center justify-center text-primary-foreground font-bold shadow-sm transition-transform group-hover:scale-105">
        M
      </div>
      <span className="font-semibold text-lg tracking-tight">MarketPulse AI</span>
    </Link>
  );
}
