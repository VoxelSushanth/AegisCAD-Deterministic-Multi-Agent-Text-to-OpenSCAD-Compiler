import React from 'react';

/**
 * StateVisualizer Component.
 * Displays real-time workflow state updates from the LangGraph agent.
 * Shows which node is currently executing and any errors encountered.
 */
export default function StateVisualizer({ currentState, error }) {
  const steps = [
    { id: 'initializing', label: 'Initializing', icon: '⚙️' },
    { id: 'extraction_complete', label: 'Extracting Entities', icon: '🔍' },
    { id: 'extraction_failed', label: 'Extraction Failed', icon: '❌' },
    { id: 'generation_complete', label: 'Generating Code', icon: '💻' },
    { id: 'generation_failed', label: 'Generation Failed', icon: '❌' },
    { id: 'validation_passed', label: 'Validating', icon: '✅' },
    { id: 'validation_failed', label: 'Validation Failed', icon: '⚠️' },
    { id: 'validation_error', label: 'Validation Error', icon: '🔴' },
    { id: 'complete', label: 'Complete', icon: '🎉' },
  ];

  // Map current step to active index
  const getCurrentStepIndex = () => {
    if (!currentState?.step) return -1;
    const step = steps.findIndex(s => s.id === currentState.step);
    return step >= 0 ? step : 0;
  };

  const currentStepIndex = getCurrentStepIndex();

  // Status indicators
  const getStatusColor = (index) => {
    if (index < currentStepIndex) return 'bg-green-500 border-green-600';
    if (index === currentStepIndex) return 'bg-blue-500 border-blue-600 animate-pulse';
    return 'bg-gray-200 dark:bg-gray-700 border-gray-300 dark:border-gray-600';
  };

  const getLabelColor = (index) => {
    if (index < currentStepIndex) return 'text-green-600 dark:text-green-400';
    if (index === currentStepIndex) return 'text-blue-600 dark:text-blue-400 font-semibold';
    return 'text-gray-400 dark:text-gray-500';
  };

  return (
    <div className="w-full max-w-4xl mx-auto p-4">
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-md border border-gray-200 dark:border-gray-700 p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Workflow Status
        </h3>

        {/* Progress Steps */}
        <div className="relative">
          {/* Connection Line */}
          <div className="absolute top-6 left-0 right-0 h-0.5 bg-gray-200 dark:bg-gray-700" />
          
          <div className="relative flex justify-between">
            {steps.map((step, index) => (
              <div key={step.id} className="flex flex-col items-center">
                {/* Step Icon */}
                <div
                  className={`
                    w-12 h-12 rounded-full border-4 flex items-center justify-center text-xl
                    transition-all duration-300 z-10
                    ${getStatusColor(index)}
                  `}
                >
                  {step.icon}
                </div>
                
                {/* Step Label */}
                <span className={`mt-2 text-xs text-center ${getLabelColor(index)}`}>
                  {step.label}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Additional Info */}
        <div className="mt-6 space-y-3">
          {/* Retry Counter */}
          {currentState?.retries > 0 && (
            <div className="flex items-center gap-2 text-amber-600 dark:text-amber-400">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              <span className="text-sm font-medium">
                Retry attempt {currentState.retries} of 3
              </span>
            </div>
          )}

          {/* Error Display */}
          {error && (
            <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-3">
              <div className="flex items-start gap-2">
                <svg className="w-5 h-5 text-red-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div>
                  <p className="text-sm font-medium text-red-800 dark:text-red-200">Error</p>
                  <p className="text-xs text-red-600 dark:text-red-300 mt-1 font-mono">
                    {error}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Success Message */}
          {currentState?.is_complete && (
            <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-3">
              <div className="flex items-center gap-2">
                <svg className="w-5 h-5 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <p className="text-sm font-medium text-green-800 dark:text-green-200">
                  Model generated successfully!
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
