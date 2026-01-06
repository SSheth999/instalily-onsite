/**
 * React Query hooks for evaluations
 */

import { useQuery } from '@tanstack/react-query';
import { apiService } from '../services/api_client';
import type { EvaluationScore } from '../types';

export const useEvaluation = (gafId: string, enabled: boolean = true) => {
  return useQuery<EvaluationScore>({
    queryKey: ['evaluation', gafId],
    queryFn: () => apiService.getContractorEvaluation(gafId),
    enabled: enabled && !!gafId,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

export const useTopContractors = (limit: number = 20, minScore?: number) => {
  return useQuery({
    queryKey: ['top-contractors', limit, minScore],
    queryFn: () => apiService.getTopContractors(limit, minScore),
  });
};

