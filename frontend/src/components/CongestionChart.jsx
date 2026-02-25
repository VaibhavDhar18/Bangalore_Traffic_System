import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

function CongestionChart({ flowData }) {
  // Prepare data for chart
  const chartData = flowData.slice(0, 8).map(road => ({
    name: road.road.length > 15 ? road.road.substring(0, 15) + '...' : road.road,
    speed: road.currentSpeed,
    freeFlowSpeed: road.freeFlowSpeed
  }));

  return (
    <div className="bg-white rounded-xl shadow-lg p-6">
      <h2 className="text-2xl font-bold text-gray-900 mb-4">
        Current Speed vs Free Flow Speed
      </h2>
      <p className="text-gray-600 mb-6">
        Comparison of current traffic speeds with ideal free-flow conditions
      </p>
      
      <ResponsiveContainer width="100%" height={400}>
        <BarChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis 
            dataKey="name" 
            angle={-45} 
            textAnchor="end" 
            height={100}
            tick={{ fontSize: 12 }}
          />
          <YAxis 
            label={{ value: 'Speed (km/h)', angle: -90, position: 'insideLeft' }}
          />
          <Tooltip />
          <Legend />
          <Bar dataKey="speed" fill="#3b82f6" name="Current Speed" />
          <Bar dataKey="freeFlowSpeed" fill="#10b981" name="Free Flow Speed" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default CongestionChart;