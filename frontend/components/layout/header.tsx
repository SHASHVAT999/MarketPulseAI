'use client';

import { useState, useRef, useEffect } from 'react';
import { Bell, Search, Loader2 } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { useAuthStore } from '@/store/auth-store';
import { useSearch } from '@/hooks/useSearch';
import Link from 'next/link';

export function Header() {
  const { user } = useAuthStore();
  const [query, setQuery] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const { data: searchResults, isLoading } = useSearch(query);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <header className="h-16 border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 sticky top-0 z-10 flex items-center justify-between px-6">
      <div className="flex-1 flex items-center max-w-md" ref={containerRef}>
        <div className="relative w-full">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input 
            type="search" 
            placeholder="Search markets, companies, events..." 
            className="w-full pl-9 bg-muted/50 border-none focus-visible:ring-1 focus-visible:ring-ring"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setIsOpen(true);
            }}
            onFocus={() => setIsOpen(true)}
          />
          
          {isOpen && query.length > 0 && (
            <div className="absolute top-full left-0 right-0 mt-2 bg-popover text-popover-foreground border border-border rounded-md shadow-md max-h-96 overflow-y-auto z-50">
              {isLoading ? (
                <div className="p-4 flex justify-center items-center text-muted-foreground">
                  <Loader2 className="w-5 h-5 animate-spin" />
                </div>
              ) : searchResults?.results && searchResults.results.length > 0 ? (
                <div className="flex flex-col py-2">
                  {searchResults.results.map((result) => (
                    <Link 
                      key={result.id} 
                      href={result.url || (result.type === 'company' ? `/company/${result.id}` : `/events/${result.id}`)}
                      className="px-4 py-2 hover:bg-muted transition-colors flex flex-col gap-1"
                      onClick={() => setIsOpen(false)}
                    >
                      <span className="font-medium text-sm">{result.title}</span>
                      <span className="text-xs text-muted-foreground capitalize">{result.type}</span>
                    </Link>
                  ))}
                </div>
              ) : (
                <div className="p-4 text-sm text-muted-foreground text-center">
                  No results found.
                </div>
              )}
            </div>
          )}
        </div>
      </div>
      
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" className="text-muted-foreground">
          <Bell className="h-5 w-5" />
        </Button>
        
        {user ? (
          <div className="h-8 w-8 rounded-full bg-primary/20 flex items-center justify-center text-sm font-medium text-primary">
            {user.name.charAt(0)}
          </div>
        ) : (
          <Button variant="secondary" size="sm">Sign In</Button>
        )}
      </div>
    </header>
  );
}
