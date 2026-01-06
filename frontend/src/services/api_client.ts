/**
 * API Service Layer
 */

import axios from 'axios';
import type { Contractor, EvaluationScore, Insight, MarketSummary } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8001';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const apiService = {
  // Contractors
  getContractors: async (filters?: {
    tier?: string;
    state?: string;
    city?: string;
    min_score?: number;
    max_score?: number;
    limit?: number;
    offset?: number;
  }): Promise<Contractor[]> => {
    const response = await api.get('/api/contractors', { params: filters });
    return response.data;
  },

  getContractor: async (gafId: string): Promise<Contractor> => {
    const response = await api.get(`/api/contractors/${gafId}`);
    return response.data;
  },

  // Insights
  getContractorInsights: async (gafId: string): Promise<Insight> => {
    const response = await api.get(`/api/insights/contractors/${gafId}`);
    return response.data.insights;
  },

  // Evaluations
  getContractorEvaluation: async (gafId: string): Promise<EvaluationScore> => {
    const response = await api.get(`/api/evaluations/contractors/${gafId}`);
    return response.data;
  },

  getTopContractors: async (limit: number = 20, minScore?: number): Promise<any[]> => {
    const response = await api.get('/api/evaluations/top', {
      params: { limit, min_score: minScore },
    });
    return response.data;
  },

  // Search
  searchContractors: async (query: string, filters?: {
    tier?: string;
    state?: string;
    city?: string;
    min_score?: number;
    max_score?: number;
    limit?: number;
  }): Promise<{ results: Contractor[]; count: number }> => {
    const response = await api.get('/api/search', {
      params: { q: query, ...filters },
    });
    return response.data;
  },

  findSimilarContractors: async (gafId: string, limit: number = 10): Promise<any> => {
    const response = await api.get(`/api/search/similar/${gafId}`, {
      params: { limit },
    });
    return response.data;
  },

  // Markets
  getMarkets: async (state?: string, limit: number = 100): Promise<MarketSummary[]> => {
    const response = await api.get('/api/markets', {
      params: { state, limit },
    });
    return response.data;
  },

  getMarketInsights: async (state: string, city: string): Promise<any> => {
    const response = await api.get(`/api/markets/${state}/${city}/insights`);
    return response.data;
  },
};

