/**
 * Insights Dropdown Component
 * Fetches and displays AI insights for a contractor
 */

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useInsights } from '../hooks/useInsights';
import { useEvaluation } from '../hooks/useEvaluations';
import { EvaluationScore } from './EvaluationScore';
import { TalkingPoints } from './TalkingPoints';
import { Loader2, AlertCircle } from 'lucide-react';

interface InsightsDropdownProps {
  gafId: string;
}

export const InsightsDropdown = ({ gafId }: InsightsDropdownProps) => {
  const [activeTab, setActiveTab] = useState<'overview' | 'talking' | 'opportunities'>('overview');
  
  const { data: insights, isLoading: insightsLoading, error: insightsError } = useInsights(gafId, true);
  const { data: evaluation, isLoading: evalLoading, error: evalError } = useEvaluation(gafId, true);

  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'talking', label: 'Talking Points' },
    { id: 'opportunities', label: 'Opportunities' },
  ];

  if (insightsLoading || evalLoading) {
    return (
      <div className="flex items-center justify-center p-8">
        <Loader2 className="w-6 h-6 animate-spin text-primary-500" />
        <span className="ml-2 text-gray-600">Loading insights...</span>
      </div>
    );
  }

  if (insightsError || evalError) {
    return (
      <div className="flex items-center justify-center p-8 text-red-600">
        <AlertCircle className="w-5 h-5 mr-2" />
        <span>Error loading insights. Please try again.</span>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="bg-white rounded-2xl border-2 border-blue-200/60 shadow-2xl overflow-hidden"
      style={{ fontFamily: 'Roboto, sans-serif', boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)' }}
    >
      {/* Tabs */}
      <div className="border-b-2 border-blue-100 bg-gradient-to-r from-blue-50 via-indigo-50/50 to-purple-50/30">
        <nav className="flex space-x-2 px-6 py-1">
          {tabs.map((tab) => (
            <motion.button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              whileHover={{ scale: 1.05, y: -2 }}
              whileTap={{ scale: 0.95 }}
              className={`relative px-6 py-4 text-sm font-semibold transition-all duration-300 rounded-t-lg ${
                activeTab === tab.id
                  ? 'text-blue-700 bg-white shadow-md'
                  : 'text-gray-600 hover:text-blue-600 hover:bg-white/50'
              }`}
              style={{ fontFamily: 'Roboto, sans-serif', fontWeight: activeTab === tab.id ? 600 : 500 }}
            >
              {tab.label}
              {activeTab === tab.id && (
                <motion.div
                  layoutId="activeTab"
                  className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-blue-500 via-indigo-500 to-purple-500 rounded-t-full"
                  transition={{ type: "spring", bounce: 0.3, duration: 0.6 }}
                />
              )}
            </motion.button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div className="p-8 bg-gradient-to-br from-white to-blue-50/20 overflow-x-hidden">
        <AnimatePresence mode="wait">
          {activeTab === 'overview' && (
            <motion.div
              key="overview"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.3 }}
              className="space-y-6"
            >
              {evaluation && <EvaluationScore evaluation={evaluation} />}
              
              {insights?.summary && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.1 }}
                  className="bg-gradient-to-br from-white via-blue-50/40 to-indigo-50/30 rounded-2xl p-7 border-2 border-blue-200/40 shadow-lg"
                >
                  <h3 className="text-xl font-bold text-gray-900 mb-5 flex items-center gap-3" style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 700 }}>
                    <span className="w-1.5 h-8 bg-gradient-to-b from-blue-500 via-indigo-500 to-purple-500 rounded-full shadow-md"></span>
                    Summary
                  </h3>
                  <p className="text-gray-700 leading-relaxed text-base mb-6 pl-4" style={{ fontFamily: 'Roboto, sans-serif' }}>{insights.summary.summary}</p>
                  
                  {insights.summary.key_strengths && insights.summary.key_strengths.length > 0 && (
                    <div className="mt-6">
                      <h4 className="font-semibold text-gray-900 mb-4 text-base flex items-center gap-2" style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 600 }}>
                        <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                        Key Strengths
                      </h4>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {insights.summary.key_strengths.map((strength, idx) => (
                          <motion.div
                            key={idx}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: 0.2 + idx * 0.1 }}
                            whileHover={{ scale: 1.02, x: 4 }}
                            className="flex items-start gap-3 p-4 bg-white/80 rounded-xl border border-blue-100 shadow-sm hover:shadow-md transition-all"
                          >
                            <span className="text-blue-600 mt-0.5 text-lg font-bold">✓</span>
                            <span className="text-gray-700 text-sm leading-relaxed" style={{ fontFamily: 'Roboto, sans-serif' }}>{strength}</span>
                          </motion.div>
                        ))}
                      </div>
                    </div>
                  )}
                </motion.div>
              )}
            </motion.div>
          )}

          {activeTab === 'talking' && (
            <motion.div
              key="talking"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.3 }}
            >
              {insights?.talking_points?.points ? (
                <TalkingPoints points={insights.talking_points.points} />
              ) : (
                <motion.p
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-gray-500 text-center py-12 text-base"
                  style={{ fontFamily: 'Roboto, sans-serif' }}
                >
                  No talking points available yet.
                </motion.p>
              )}
            </motion.div>
          )}

          {activeTab === 'opportunities' && (
            <motion.div
              key="opportunities"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.3 }}
            >
              {insights?.opportunities && insights.opportunities.length > 0 ? (
                <div className="space-y-4">
                  {insights.opportunities.map((opp, idx) => (
                    <motion.div
                      key={idx}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: idx * 0.1 }}
                      whileHover={{ scale: 1.03, y: -3, boxShadow: '0 10px 25px -5px rgba(59, 130, 246, 0.3)' }}
                      className="p-6 bg-gradient-to-br from-blue-50 via-indigo-50/50 to-purple-50/30 rounded-2xl border-2 border-blue-300/60 shadow-lg hover:shadow-xl transition-all duration-300 mb-5"
                    >
                      <h4 className="font-bold text-blue-900 text-lg mb-3 flex items-center gap-3" style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 700 }}>
                        <span className="w-3 h-3 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full shadow-md"></span>
                        {opp.type || 'Opportunity'}
                      </h4>
                      <p className="text-blue-800 mt-2 leading-relaxed text-base pl-6" style={{ fontFamily: 'Roboto, sans-serif' }}>{opp.description || opp}</p>
                    </motion.div>
                  ))}
                </div>
              ) : (
                <motion.p
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-gray-500 text-center py-12 text-base"
                  style={{ fontFamily: 'Roboto, sans-serif' }}
                >
                  No opportunities identified yet.
                </motion.p>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  );
};

