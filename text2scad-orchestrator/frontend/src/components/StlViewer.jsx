import React, { useRef, useMemo } from 'react';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Stage, Environment } from '@react-three/drei';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader';

/**
 * STLModel Component.
 * Internal component that loads and renders the STL geometry.
 */
function STLModel({ stlBlob }) {
  const geometry = useMemo(() => {
    if (!stlBlob) return null;

    try {
      const loader = new STLLoader();
      const url = URL.createObjectURL(stlBlob);
      const loadedGeometry = loader.load(url);
      
      // Center the geometry
      loadedGeometry.center();
      
      // Rotate to have flat side down (optional, depends on coordinate system)
      loadedGeometry.rotateX(-Math.PI / 2);
      
      return loadedGeometry;
    } catch (error) {
      console.error('Failed to load STL:', error);
      return null;
    }
  }, [stlBlob]);

  if (!geometry) {
    return (
      <mesh>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color="#6366f1" wireframe />
      </mesh>
    );
  }

  return (
    <primitive object={geometry}>
      <meshStandardMaterial
        color="#6366f1"
        metalness={0.3}
        roughness={0.4}
        side={2} // DoubleSide
      />
    </primitive>
  );
}

/**
 * StlViewer Component.
 * Main Three.js canvas for rendering STL files with proper lighting and controls.
 */
export default function StlViewer({ stlBlob, isLoading }) {
  return (
    <div className="w-full h-full min-h-[400px] bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800 rounded-xl overflow-hidden border border-gray-200 dark:border-gray-700">
      {isLoading ? (
        <div className="w-full h-full flex items-center justify-center">
          <div className="text-center">
            <div className="relative w-16 h-16 mx-auto mb-4">
              <div className="absolute inset-0 border-4 border-blue-200 dark:border-blue-900 rounded-full"></div>
              <div className="absolute inset-0 border-4 border-blue-500 rounded-full border-t-transparent animate-spin"></div>
            </div>
            <p className="text-gray-600 dark:text-gray-300 font-medium">Loading 3D Model...</p>
            <p className="text-sm text-gray-400 dark:text-gray-500 mt-1">This may take a moment</p>
          </div>
        </div>
      ) : stlBlob ? (
        <Canvas camera={{ position: [5, 5, 5], fov: 50 }} dpr={[1, 2]}>
          {/* Lighting setup */}
          <ambientLight intensity={0.5} />
          <directionalLight position={[10, 10, 5]} intensity={1} castShadow />
          <directionalLight position={[-10, -10, -5]} intensity={0.3} />
          
          {/* Environment for realistic reflections */}
          <Environment preset="city" />
          
          {/* Stage provides nice preset lighting and shadows */}
          <Stage 
            environment={null} 
            intensity={0.5}
            contactShadow={{ opacity: 0.5, blur: 2, y: -0.5 }}
          >
            <STLModel stlBlob={stlBlob} />
          </Stage>
          
          {/* Orbit controls for interactive viewing */}
          <OrbitControls
            autoRotate={!isLoading && stlBlob}
            autoRotateSpeed={0.5}
            enablePan={true}
            enableZoom={true}
            minPolarAngle={0}
            maxPolarAngle={Math.PI}
            makeDefault
          />
          
          {/* Grid helper for scale reference */}
          <gridHelper args={[10, 10, '#4b5563', '#6b7280']} position={[0, -0.01, 0]} />
        </Canvas>
      ) : (
        <div className="w-full h-full flex items-center justify-center">
          <div className="text-center p-8">
            <svg
              className="w-20 h-20 mx-auto text-gray-300 dark:text-gray-600 mb-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"
              />
            </svg>
            <p className="text-gray-500 dark:text-gray-400 font-medium">
              No 3D model loaded
            </p>
            <p className="text-sm text-gray-400 dark:text-gray-500 mt-1">
              Describe your model above to generate it
            </p>
          </div>
        </div>
      )}
      
      {/* Viewer instructions overlay */}
      {stlBlob && !isLoading && (
        <div className="absolute bottom-4 right-4 bg-white/90 dark:bg-gray-800/90 backdrop-blur px-3 py-2 rounded-lg shadow-md border border-gray-200 dark:border-gray-700">
          <p className="text-xs text-gray-600 dark:text-gray-300">
            🖱️ Drag to rotate • Scroll to zoom • Right-click to pan
          </p>
        </div>
      )}
    </div>
  );
}
