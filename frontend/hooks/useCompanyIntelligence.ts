import { useQuery } from '@tanstack/react-query';
import { companyApi } from '@/services/api';

export function useCompanyIntelligence(identifier: string) {
  return useQuery({
    queryKey: ['companyIntelligence', identifier],
    queryFn: () => companyApi.getCompanyIntelligence(identifier),
    enabled: !!identifier,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}
