/**
 * Dashboard Page - Contractors List with Dropdowns
 */

import { useState } from 'react';
import { motion } from 'framer-motion';
import { useContractors } from '../hooks/useContractors';
import { ContractorRow } from '../components/ContractorRow';
import { SearchBar } from '../components/SearchBar';
import { Filters } from '../components/Filters';
import { Loader2, TrendingUp, BarChart3 } from 'lucide-react';

export const Dashboard = () => {
  const [filters, setFilters] = useState<{
    tier?: string;
    state?: string;
    city?: string;
    min_score?: number;
    max_score?: number;
  }>({});
  
  const [searchQuery, setSearchQuery] = useState('');
  
  const { data: contractors, isLoading, error } = useContractors(filters);

  const filteredContractors = contractors?.filter((c) => {
    if (!searchQuery) return true;
    const query = searchQuery.toLowerCase();
    return (
      c.name?.toLowerCase().includes(query) ||
      c.city?.toLowerCase().includes(query) ||
      c.state?.toLowerCase().includes(query)
    );
  }) || [];

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 via-blue-50/30 to-indigo-50/30" style={{ fontFamily: 'Roboto, sans-serif' }}>
      {/* Header */}
      <motion.header 
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.5 }}
        className="bg-white/80 backdrop-blur-lg border-b border-gray-200/50 shadow-lg mb-8"
      >
        <div className="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 py-6">
          <div className="flex items-center justify-between">
            <div>
              <motion.h1 
                initial={{ x: -20, opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                transition={{ delay: 0.1 }}
                className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent mb-2"
                style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 700 }}
              >
                Sales Intelligence Dashboard
              </motion.h1>
              <motion.p 
                initial={{ x: -20, opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                transition={{ delay: 0.2 }}
                className="text-base text-gray-600 flex items-center gap-2"
                style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 400 }}
              >
                <BarChart3 className="w-4 h-4" />
                Contractor insights and evaluation scores
              </motion.p>
            </div>
            {contractors && (
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: 0.3, type: "spring" }}
                className="hidden md:flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-blue-500 to-indigo-500 text-white rounded-lg shadow-lg"
              >
                <TrendingUp className="w-5 h-5" />
                <span className="font-semibold text-base" style={{ fontFamily: 'Roboto, sans-serif' }}>{contractors.length} Contractors</span>
              </motion.div>
            )}
          </div>
        </div>
      </motion.header>

      {/* Filters and Search */}
      <div className="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 py-4 mb-6">
        <motion.div
          initial={{ y: 20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="bg-white/80 backdrop-blur-lg rounded-xl shadow-xl border border-gray-200/50 p-5 mb-6"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <SearchBar value={searchQuery} onChange={setSearchQuery} />
            <Filters filters={filters} onFiltersChange={setFilters} />
          </div>
        </motion.div>

        {/* Contractors List */}
        <motion.div
          initial={{ y: 20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ delay: 0.3 }}
          className="bg-white/80 backdrop-blur-lg rounded-xl shadow-xl border border-gray-200/50 overflow-x-auto min-w-full"
        >
          {/* Table Header */}
          <div className="bg-gradient-to-r from-gray-50 to-blue-50/50 border-b border-gray-200 px-8 py-4 min-w-[800px]">
            <div className="grid grid-cols-12 gap-4 text-sm font-semibold text-gray-700 items-center" style={{ fontFamily: 'Roboto, sans-serif' }}>
              <div className="col-span-4 pl-4">Contractor</div>
              <div className="col-span-2 text-center flex items-center justify-center">Score</div>
              <div className="col-span-2 text-center flex items-center justify-center">Tier</div>
              <div className="col-span-2 text-center flex items-center justify-center">Rating</div>
              <div className="col-span-2 text-center flex items-center justify-center">Reviews</div>
            </div>
          </div>

          {/* Loading State */}
          {isLoading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center justify-center p-12"
            >
              <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
              <span className="ml-3 text-gray-600 font-medium">Loading contractors...</span>
            </motion.div>
          )}

          {/* Error State */}
          {error && (
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="p-12 text-center text-red-600 bg-red-50 rounded-lg m-4"
            >
              Error loading contractors. Please try again.
            </motion.div>
          )}

          {/* Contractors */}
          {filteredContractors.length > 0 ? (
            <div>
              {filteredContractors.map((contractor, index) => (
                <motion.div
                  key={contractor.id}
                  initial={{ x: -20, opacity: 0 }}
                  animate={{ x: 0, opacity: 1 }}
                  transition={{ delay: index * 0.05 }}
                >
                  <ContractorRow contractor={contractor} />
                </motion.div>
              ))}
            </div>
          ) : (
            !isLoading && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="p-12 text-center text-gray-500"
              >
                <p className="text-lg">No contractors found.</p>
                <p className="text-sm mt-2">Try adjusting your filters or search query.</p>
              </motion.div>
            )
          )}
        </motion.div>
      </div>
    </div>
  );
};

