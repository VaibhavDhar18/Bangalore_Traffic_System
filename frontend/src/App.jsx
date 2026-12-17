import { useEffect, useState } from 'react';
import { Menu, X } from 'lucide-react';
import HomePage from './pages/HomePage';
import DashboardPage from './pages/DashboardPage';
import PredictionPage from './pages/PredictionPage';
import AboutPage from './pages/AboutPage';
import YoloDetectionPage from './pages/YoloDetectionPage';
import PlateVideoPage from './pages/PlateVideoPage';
import './App.css';

const PAGES = ['home', 'dashboard', 'prediction', 'yolo', 'plateVideo', 'about'];
const pageFromHash = () => {
  const page = window.location.hash.replace('#', '');
  return PAGES.includes(page) ? page : 'home';
};

function App() {
  // The page lives in the URL (#dashboard, #plateVideo, ...) so a refresh stays on it
  const [currentPage, setPage] = useState(pageFromHash);
  const [menuOpen, setMenuOpen] = useState(false);

  const setCurrentPage = (page) => {
    window.location.hash = page === 'home' ? '' : page;
    setPage(page);
  };

  // Browser back/forward buttons
  useEffect(() => {
    const onHashChange = () => setPage(pageFromHash());
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const renderPage = () => {
    switch (currentPage) {
      case 'home':
        return <HomePage setCurrentPage={setCurrentPage} />;
      case 'dashboard':
        return <DashboardPage />;
      case 'prediction':
        return <PredictionPage />;
      case 'yolo':
        return <YoloDetectionPage />;
      case 'plateVideo':
        return <PlateVideoPage />;
      case 'about':
        return <AboutPage />;
      default:
        return <HomePage setCurrentPage={setCurrentPage} />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation */}
      <nav className="bg-white shadow-lg sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-blue-600">
                🚦 Bangalore Traffic Analysis
              </h1>
            </div>

            {/* Desktop Menu */}
            <div className="hidden md:flex items-center space-x-8">
              <button
                onClick={() => setCurrentPage('home')}
                className={`${
                  currentPage === 'home'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-700 hover:text-blue-600'
                } px-3 py-2 text-sm font-medium transition-colors`}
              >
                Home
              </button>
              <button
                onClick={() => setCurrentPage('dashboard')}
                className={`${
                  currentPage === 'dashboard'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-700 hover:text-blue-600'
                } px-3 py-2 text-sm font-medium transition-colors`}
              >
                Dashboard
              </button>
              <button
                onClick={() => setCurrentPage('prediction')}
                className={`${
                  currentPage === 'prediction'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-700 hover:text-blue-600'
                } px-3 py-2 text-sm font-medium transition-colors`}
              >
                Prediction
              </button>
              <button
                onClick={() => setCurrentPage('yolo')}
                className={`${
                  currentPage === 'yolo'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-700 hover:text-blue-600'
                } px-3 py-2 text-sm font-medium transition-colors`}
              >
                YOLO Detect
              </button>
              <button
                onClick={() => setCurrentPage('plateVideo')}
                className={`${
                  currentPage === 'plateVideo'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-700 hover:text-blue-600'
                } px-3 py-2 text-sm font-medium transition-colors`}
              >
                Plate Video
              </button>
              <button
                onClick={() => setCurrentPage('about')}
                className={`${
                  currentPage === 'about'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-700 hover:text-blue-600'
                } px-3 py-2 text-sm font-medium transition-colors`}
              >
                About
              </button>
            </div>

            {/* Mobile menu button */}
            <div className="md:hidden flex items-center">
              <button
                onClick={() => setMenuOpen(!menuOpen)}
                className="text-gray-700 hover:text-blue-600"
              >
                {menuOpen ? <X size={24} /> : <Menu size={24} />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Menu */}
        {menuOpen && (
          <div className="md:hidden bg-white border-t">
            <div className="px-2 pt-2 pb-3 space-y-1">
              <button
                onClick={() => {
                  setCurrentPage('home');
                  setMenuOpen(false);
                }}
                className="block w-full text-left px-3 py-2 text-base font-medium text-gray-700 hover:text-blue-600 hover:bg-gray-50"
              >
                Home
              </button>
              <button
                onClick={() => {
                  setCurrentPage('dashboard');
                  setMenuOpen(false);
                }}
                className="block w-full text-left px-3 py-2 text-base font-medium text-gray-700 hover:text-blue-600 hover:bg-gray-50"
              >
                Dashboard
              </button>
              <button
                onClick={() => {
                  setCurrentPage('prediction');
                  setMenuOpen(false);
                }}
                className="block w-full text-left px-3 py-2 text-base font-medium text-gray-700 hover:text-blue-600 hover:bg-gray-50"
              >
                Prediction
              </button>
              <button
                onClick={() => {
                  setCurrentPage('yolo');
                  setMenuOpen(false);
                }}
                className="block w-full text-left px-3 py-2 text-base font-medium text-gray-700 hover:text-blue-600 hover:bg-gray-50"
              >
                YOLO Detect
              </button>
              <button
                onClick={() => {
                  setCurrentPage('plateVideo');
                  setMenuOpen(false);
                }}
                className="block w-full text-left px-3 py-2 text-base font-medium text-gray-700 hover:text-blue-600 hover:bg-gray-50"
              >
                Plate Video
              </button>
              <button
                onClick={() => {
                  setCurrentPage('about');
                  setMenuOpen(false);
                }}
                className="block w-full text-left px-3 py-2 text-base font-medium text-gray-700 hover:text-blue-600 hover:bg-gray-50"
              >
                About
              </button>
            </div>
          </div>
        )}
      </nav>

      {/* Page Content */}
      <main>{renderPage()}</main>

      {/* Footer */}
      <footer className="bg-gray-800 text-white mt-16">
        <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
          <div className="text-center">
            <p className="text-sm">
              © 2025 Bangalore Traffic Analysis System. Powered by TomTom API & ML.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;