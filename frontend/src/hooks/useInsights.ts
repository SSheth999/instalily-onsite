/**
 * React Query hooks for insights
 */

import { useQuery } from '@tanstack/react-query';
import { apiService } from '../services/api_client';
import type { Insight } from '../types';

export const useInsights = (gafId: string, enabled: boolean = true) => {
  return useQuery<Insight>({
    queryKey: ['insights', gafId],
    queryFn: () => apiService.getContractorInsights(gafId),
    enabled: enabled && !!gafId,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

