import { useQuery } from '@tanstack/react-query';
import { eventsApi } from '@/services/api';

export function useHomeData() {
  return useQuery({
    queryKey: ['home', 'latestEvents'],
    queryFn: () => eventsApi.getLatestEvents(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}
