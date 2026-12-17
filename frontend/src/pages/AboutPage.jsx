import { Target, Database, Brain, Map, Users, TrendingUp } from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">

        {/* Header */}
        <div className="text-center mb-16">
          <h1 className="text-5xl font-bold text-gray-900 mb-4">
            About the System
          </h1>
          <p className="text-xl text-gray-600 max-w-3xl mx-auto">
            A comprehensive traffic analysis and prediction platform powered by
            real-time data and machine learning.
          </p>
        </div>

        {/* Mission */}
        <div className="bg-white rounded-2xl shadow-lg p-8 mb-8">
          <div className="flex items-center gap-3 mb-6">
            <Target className="text-blue-600" size={32} />
            <h2 className="text-3xl font-bold text-gray-900">Our Mission</h2>
          </div>
          <p className="text-gray-700 text-lg leading-relaxed">
            Bangalore faces severe traffic congestion affecting millions daily.
            Our system aims to provide data-driven insights to help city planners,
            commuters, and policymakers make informed decisions about urban mobility
            and public transport optimization.
          </p>
        </div>

        {/* How It Works */}
        <div className="bg-white rounded-2xl shadow-lg p-8 mb-8">
          <h2 className="text-3xl font-bold text-gray-900 mb-8">How It Works</h2>

          <div className="grid md:grid-cols-2 gap-6">

            {/* Real-time Monitoring */}
            <div className="p-6 bg-blue-50 rounded-xl border border-blue-200">
              <div className="flex items-center gap-3 mb-4">
                <Map className="text-blue-600" size={28} />
                <h3 className="text-xl font-bold text-gray-900">Real-time Monitoring</h3>
              </div>
              <p className="text-gray-700">
                We integrate with TomTom's Traffic API to fetch live traffic flow data,
                incident reports, and congestion levels across major Bangalore roads.
                Data is refreshed every 2 minutes for accuracy.
              </p>
            </div>

            {/* AI Prediction */}
            <div className="p-6 bg-purple-50 rounded-xl border border-purple-200">
              <div className="flex items-center gap-3 mb-4">
                <Brain className="text-purple-600" size={28} />
                <h3 className="text-xl font-bold text-gray-900">Congestion Predictions</h3>
              </div>
              <p className="text-gray-700">
                Estimates how much peak-hour congestion drops when private vehicles are
                replaced by public transport, using the BPR volume-delay function from
                traffic engineering with each road&apos;s capacity and peak traffic.
              </p>
            </div>

            {/* Visualization */}
            <div className="p-6 bg-green-50 rounded-xl border border-green-200">
              <div className="flex items-center gap-3 mb-4">
                <TrendingUp className="text-green-600" size={28} />
                <h3 className="text-xl font-bold text-gray-900">Data Visualization</h3>
              </div>
              <p className="text-gray-700">
                Interactive maps and charts display traffic patterns, congestion levels,
                and trends. Color-coded layers make it easy to identify problem areas.
              </p>
            </div>

            {/* User Impact */}
            <div className="p-6 bg-orange-50 rounded-xl border border-orange-200">
              <div className="flex items-center gap-3 mb-4">
                <Users className="text-orange-600" size={28} />
                <h3 className="text-xl font-bold text-gray-900">Community Impact</h3>
              </div>
              <p className="text-gray-700">
                By promoting public transport adoption through data-driven insights,
                we aim to reduce traffic congestion, lower emissions, and improve
                quality of life for Bangalore residents.
              </p>
            </div>

          </div>
        </div>

        {/* Technology Stack */}
        <div className="bg-white rounded-2xl shadow-lg p-8 mb-8">
          <div className="flex items-center gap-3 mb-6">
            <Database className="text-green-600" size={32} />
            <h2 className="text-3xl font-bold text-gray-900">Technology Stack</h2>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <h3 className="font-bold text-gray-900 mb-3 text-lg">Frontend</h3>
              <ul className="space-y-2 text-gray-700">
                <li>• React + Vite</li>
                <li>• TailwindCSS</li>
                <li>• Recharts</li>
                <li>• Axios</li>
              </ul>
            </div>

            <div>
              <h3 className="font-bold text-gray-900 mb-3 text-lg">Backend</h3>
              <ul className="space-y-2 text-gray-700">
                <li>• Python Flask API</li>
                <li>• YOLOv8 + EasyOCR (PyTorch)</li>
                <li>• TomTom Traffic API</li>
                <li>• BPR traffic model, SQLite history</li>
              </ul>
            </div>
          </div>
        </div>

        {/* Causes of Congestion */}
        <div className="bg-white rounded-2xl shadow-lg p-8 mb-8">
          <h2 className="text-3xl font-bold text-gray-900 mb-6">
            What Causes Bangalore's Congestion?
          </h2>

          <div className="space-y-4 text-gray-700 text-lg">
            <p>
              <strong>1. Rapid Urbanization:</strong> Over 12 million people live in Bangalore,
              but infrastructure has not scaled proportionally.
            </p>
            <p>
              <strong>2. High Vehicle Density:</strong> Over 8 million registered vehicles
              compete for limited road space, leading to bottlenecks.
            </p>
            <p>
              <strong>3. Inadequate Public Transport:</strong> Metro and buses exist, but gaps
              in coverage force many to rely on private vehicles.
            </p>
            <p>
              <strong>4. Road Infrastructure:</strong> Ongoing construction, narrow roads, and
              poor traffic management worsen congestion.
            </p>
          </div>
        </div>

        {/* Solution */}
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-2xl shadow-lg p-8">
          <h2 className="text-3xl font-bold mb-4">The Solution</h2>
          <p className="text-lg leading-relaxed mb-4">
            By encouraging public transport adoption through data-driven predictions,
            even replacing a few hundred private vehicles can significantly improve traffic flow.
          </p>
          <p className="text-lg leading-relaxed">
            This system gives policymakers actionable insights and helps commuters
            understand the collective impact of choosing public transport.
          </p>
        </div>

        {/* API Note */}
        <div className="mt-8 bg-yellow-50 border border-yellow-200 rounded-xl p-6">
          <h3 className="font-bold text-yellow-900 mb-2">TomTom API - Free Tier</h3>
          <p className="text-yellow-800 text-sm">
            This project uses TomTom's free tier API (2,500 requests/day).
            Results are cached to avoid exceeding limits. For production, a paid plan is recommended.
          </p>
        </div>

      </div>
    </div>
  );
}
