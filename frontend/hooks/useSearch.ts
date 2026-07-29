import { useQuery } from '@tanstack/react-query';
import { searchApi } from '@/services/api';

export function useSearch(query: string, types?: string[]) {
  return useQuery({
    queryKey: ['search', query, types],
    queryFn: () => searchApi.search(query, types),
    enabled: query.length > 0,
    staleTime: 60 * 1000, // 1 minute
  });
}
