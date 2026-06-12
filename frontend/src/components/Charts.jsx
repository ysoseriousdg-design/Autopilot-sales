import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { useState, useEffect } from 'react';
import { api } from '../lib/api';

export function FunnelChart({ stages }) {
  const data = stages || [];
  const reversed = [...data].reverse();

  return (
    <div className="space-y-3">
      {reversed.map((stage) => {
        const pct = stage.count / Math.max(...data.map(s => s.count));
        return (
          <div key={stage.name} className="flex items-center gap-3">
            <div className="w-24 text-right text-sm text-gray-400">{stage.name}</div>
            <div className="flex-1 bg-gray-800 rounded-full h-8 relative overflow-hidden">
              <div
                className="h-full rounded-full flex items-center justify-end pr-3 transition-all duration-500"
                style={{
                  width: `${Math.max(pct * 100, 5)}%`,
                  backgroundColor: stage.color,
                }}
              >
                <span className="text-xs text-white font-medium">{stage.count}</span>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function DailyStatsChart() {
  const [data, setData] = useState([]);

  useEffect(() => {
    api.getDailyStats().then((res) => {
      if (res?.outreach) setData(res.outreach);
    });
  }, []);

  if (data.length === 0) return <div className="h-48 flex items-center justify-center text-gray-500 text-sm">Loading chart...</div>;

  return (
    <div className="h-48">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} barGap={2}>
          <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#6B7280' }}
            tickFormatter={(v) => v.slice(5)} />
          <YAxis tick={{ fontSize: 10, fill: '#6B7280' }} />
          <Tooltip
            contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: 8 }}
            labelStyle={{ color: '#E5E7EB' }}
          />
          <Bar dataKey="emails_sent" name="Emails" fill="#3B82F6" radius={[2, 2, 0, 0]} />
          <Bar dataKey="linkedin_sent" name="LinkedIn" fill="#8B5CF6" radius={[2, 2, 0, 0]} />
          <Bar dataKey="replies" name="Replies" fill="#10B981" radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
