import { useQuery } from '@tanstack/react-query';
import { eventsApi } from '@/services/api';

export function useEventIntelligence(eventId: string | number) {
  const eventQuery = useQuery({
    queryKey: ['events', eventId],
    queryFn: () => eventsApi.getEvent(eventId),
    enabled: !!eventId,
  });

  const intelligenceQuery = useQuery({
    queryKey: ['events', eventId, 'intelligence'],
    queryFn: () => eventsApi.getEventIntelligence(eventId),
    enabled: !!eventId,
  });

  const reasoningQuery = useQuery({
    queryKey: ['events', eventId, 'reasoning'],
    queryFn: () => eventsApi.getEventReasoning(eventId),
    enabled: !!eventId,
    retry: 1, // Don't retry too many times if reasoning isn't ready
  });

  const isLoading = eventQuery.isLoading || intelligenceQuery.isLoading || reasoningQuery.isLoading;
  const isError = eventQuery.isError || intelligenceQuery.isError || reasoningQuery.isError;
  const error = eventQuery.error || intelligenceQuery.error || reasoningQuery.error;

  return {
    event: eventQuery.data,
    intelligence: intelligenceQuery.data,
    reasoning: reasoningQuery.data,
    isLoading,
    isError,
    error,
    refetchAll: () => {
      eventQuery.refetch();
      intelligenceQuery.refetch();
      reasoningQuery.refetch();
    }
  };
}
