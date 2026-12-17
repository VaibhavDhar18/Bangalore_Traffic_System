import { ArrowRight, TrendingUp, Map, Brain } from 'lucide-react';

function HomePage({ setCurrentPage }) {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      {/* Hero Section */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-16">
        <div className="text-center">
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6">
            Bangalore Traffic
            <span className="block text-blue-600 mt-2">Analysis & Prediction</span>
          </h1>
          <p className="text-xl text-gray-600 mb-8 max-w-3xl mx-auto">
            Real-time traffic monitoring and AI-powered congestion prediction system
            for Bangalore city. Analyze traffic patterns and predict congestion reduction
            with public transport optimization.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <button
              onClick={() => setCurrentPage('dashboard')}
              className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 rounded-lg font-semibold transition-all transform hover:scale-105 flex items-center justify-center gap-2"
            >
              View Dashboard
              <ArrowRight size={20} />
            </button>
            <button
              onClick={() => setCurrentPage('prediction')}
              className="bg-white hover:bg-gray-50 text-blue-600 border-2 border-blue-600 px-8 py-3 rounded-lg font-semibold transition-all transform hover:scale-105"
            >
              Try Prediction
            </button>
          </div>
        </div>
      </div>

      {/* Feature Cards */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid md:grid-cols-3 gap-8">
          {/* Card 1 */}
          <div
            onClick={() => setCurrentPage('dashboard')}
            className="bg-white p-8 rounded-2xl shadow-lg hover:shadow-2xl transition-all cursor-pointer transform hover:-translate-y-2"
          >
            <div className="bg-blue-100 w-16 h-16 rounded-full flex items-center justify-center mb-6">
              <Map className="text-blue-600" size={32} />
            </div>
            <h3 className="text-2xl font-bold text-gray-900 mb-3">
              Live Traffic Dashboard
            </h3>
            <p className="text-gray-600 mb-4">
              Real-time traffic flow visualization with TomTom API integration.
              Monitor congestion levels, incidents, and road conditions across Bangalore.
            </p>
            <div className="text-blue-600 font-semibold flex items-center gap-2">
              Explore Dashboard
              <ArrowRight size={18} />
            </div>
          </div>

          {/* Card 2 */}
          <div
            onClick={() => setCurrentPage('prediction')}
            className="bg-white p-8 rounded-2xl shadow-lg hover:shadow-2xl transition-all cursor-pointer transform hover:-translate-y-2"
          >
            <div className="bg-purple-100 w-16 h-16 rounded-full flex items-center justify-center mb-6">
              <Brain className="text-purple-600" size={32} />
            </div>
            <h3 className="text-2xl font-bold text-gray-900 mb-3">
              Congestion Prediction
            </h3>
            <p className="text-gray-600 mb-4">
              Estimate congestion reduction with a traffic-engineering model. See the impact
              of replacing private vehicles with public transport.
            </p>
            <div className="text-purple-600 font-semibold flex items-center gap-2">
              Make Prediction
              <ArrowRight size={18} />
            </div>
          </div>

          {/* Card 3 */}
          <div
            onClick={() => setCurrentPage('about')}
            className="bg-white p-8 rounded-2xl shadow-lg hover:shadow-2xl transition-all cursor-pointer transform hover:-translate-y-2"
          >
            <div className="bg-green-100 w-16 h-16 rounded-full flex items-center justify-center mb-6">
              <TrendingUp className="text-green-600" size={32} />
            </div>
            <h3 className="text-2xl font-bold text-gray-900 mb-3">
              About the System
            </h3>
            <p className="text-gray-600 mb-4">
              Learn about the technology behind the system, data sources,
              and how AI helps optimize urban mobility in Bangalore.
            </p>
            <div className="text-green-600 font-semibold flex items-center gap-2">
              Learn More
              <ArrowRight size={18} />
            </div>
          </div>
        </div>
      </div>

      {/* Stats Section */}
      <div className="bg-blue-600 text-white py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-4 gap-8 text-center">
            <div>
              <div className="text-4xl font-bold mb-2">10+</div>
              <div className="text-blue-100">Major Roads Monitored</div>
            </div>
            <div>
              <div className="text-4xl font-bold mb-2">Real-time</div>
              <div className="text-blue-100">Traffic Updates</div>
            </div>
            <div>
              <div className="text-4xl font-bold mb-2">AI-Powered</div>
              <div className="text-blue-100">Predictions</div>
            </div>
            <div>
              <div className="text-4xl font-bold mb-2">24/7</div>
              <div className="text-blue-100">Monitoring</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default HomePage;