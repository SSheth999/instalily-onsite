/**
 * React Query hooks for contractors
 */

import { useQuery } from '@tanstack/react-query';
import { apiService } from '../services/api_client';
import type { Contractor } from '../types';

export const useContractors = (filters?: {
  tier?: string;
  state?: string;
  city?: string;
  min_score?: number;
  max_score?: number;
}) => {
  return useQuery<Contractor[]>({
    queryKey: ['contractors', filters],
    queryFn: () => apiService.getContractors(filters),
  });
};

export const useContractor = (gafId: string) => {
  return useQuery<Contractor>({
    queryKey: ['contractor', gafId],
    queryFn: () => apiService.getContractor(gafId),
    enabled: !!gafId,
  });
};

