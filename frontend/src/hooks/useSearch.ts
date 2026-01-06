/**
 * React Query hooks for search
 */

import { useQuery } from '@tanstack/react-query';
import { apiService } from '../services/api_client';
import type { Contractor } from '../types';

export const useSearch = (
  query: string,
  filters?: {
    tier?: string;
    state?: string;
    city?: string;
    min_score?: number;
    max_score?: number;
  },
  enabled: boolean = true
) => {
  return useQuery<{ results: Contractor[]; count: number }>({
    queryKey: ['search', query, filters],
    queryFn: () => apiService.searchContractors(query, filters),
    enabled: enabled && query.length > 0,
  });
};

export const useSimilarContractors = (gafId: string, limit: number = 10) => {
  return useQuery({
    queryKey: ['similar-contractors', gafId, limit],
    queryFn: () => apiService.findSimilarContractors(gafId, limit),
    enabled: !!gafId,
  });
};

