import React, { useState, useCallback } from 'react';
import ChatInput from './components/ChatInput';
import StateVisualizer from './components/StateVisualizer';
import StlViewer from './components/StlViewer';
import { generateSTL, streamGeneration } from './utils/api';
import './index.css';

/**
 * Main Application Component.
 * Orchestrates the Text2SCAD workflow UI.
 */
function App() {
  const [stlBlob, setStlBlob] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [currentState, setCurrentState] = useState({ step: '', retries: 0, is_complete: false });
  const [error, setError] = useState(null);

  const handleGenerate = useCallback(async (prompt) => {
    setIsLoading(true);
    setError(null);
    setStlBlob(null);
    setCurrentState({ step: 'initializing', retries: 0, is_complete: false });

    try {
      // Start streaming for real-time updates
      const streamPromise = streamGeneration(prompt, (event) => {
        setCurrentState({
          step: event.step,
          retries: event.retries || 0,
          is_complete: event.is_complete || false,
        });
        
        if (event.error) {
          setError(event.error);
        }
      });

      // Generate the STL file
      const blob = await generateSTL(prompt);
      
      // Wait for stream to complete
      await streamPromise;

      setStlBlob(blob);
      setCurrentState(prev => ({ ...prev, is_complete: true, step: 'complete' }));
    } catch (err) {
      console.error('Generation failed:', err);
      setError(err.message || 'Failed to generate 3D model');
      setCurrentState(prev => ({ ...prev, step: 'validation_error' }));
    } finally {
      setIsLoading(false);
    }
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 transition-colors duration-200">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 dark:text-white">
                  Text2SCAD Orchestrator
                </h1>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  AI-Powered 3D Model Generation
                </p>
              </div>
            </div>
            
            <div className="flex items-center gap-2">
              <span className="px-3 py-1 text-xs font-medium bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 rounded-full">
                v1.0.0
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Input Section */}
        <section className="mb-8">
          <ChatInput onGenerate={handleGenerate} isLoading={isLoading} />
        </section>

        {/* State Visualizer */}
        {(isLoading || currentState.step) && (
          <section className="mb-8">
            <StateVisualizer currentState={currentState} error={error} />
          </section>
        )}

        {/* 3D Viewer */}
        <section className="mb-8">
          <div className="bg-white dark:bg-gray-800 rounded-xl shadow-md border border-gray-200 dark:border-gray-700 p-4">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                3D Model Preview
              </h2>
              {stlBlob && (
                <a
                  href={URL.createObjectURL(stlBlob)}
                  download="model.stl"
                  className="px-4 py-2 text-sm font-medium text-white bg-blue-500 hover:bg-blue-600 rounded-lg transition-colors flex items-center gap-2"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                  </svg>
                  Download STL
                </a>
              )}
            </div>
            <StlViewer stlBlob={stlBlob} isLoading={isLoading} />
          </div>
        </section>

        {/* Info Section */}
        {!stlBlob && !isLoading && (
          <section className="grid md:grid-cols-3 gap-6">
            {[
              {
                icon: '📝',
                title: 'Describe',
                description: 'Enter a natural language description of your 3D model with dimensions'
              },
              {
                icon: '🤖',
                title: 'AI Processing',
                description: 'Our agent extracts constraints, generates OpenSCAD code, and validates it'
              },
              {
                icon: '🎯',
                title: 'Download',
                description: 'Get your manufacturable STL file ready for 3D printing or CNC'
              }
            ].map((item, index) => (
              <div
                key={index}
                className="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700"
              >
                <div className="text-3xl mb-3">{item.icon}</div>
                <h3 className="font-semibold text-gray-900 dark:text-white mb-2">
                  {item.title}
                </h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  {item.description}
                </p>
              </div>
            ))}
          </section>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200 dark:border-gray-700 mt-16">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <p className="text-center text-sm text-gray-500 dark:text-gray-400">
            Text2SCAD Orchestrator • Powered by LangGraph & OpenSCAD
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;
