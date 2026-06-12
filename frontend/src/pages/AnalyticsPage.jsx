import { useState, useEffect } from 'react';
import { api } from '../lib/api';
import { FunnelChart, DailyStatsChart } from '../components/Charts';

export default function AnalyticsPage() {
  const [overview, setOverview] = useState(null);
  const [funnel, setFunnel] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getOverview(), api.getFunnel()]).then(([o, f]) => {
      if (o) setOverview(o);
      if (f) setFunnel(f);
      setLoading(false);
    });
  }, []);

  if (loading) return <div className="text-center py-12 text-gray-500">Loading analytics...</div>;

  return (
    <div className="space-y-6">
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Leads Found" value={overview?.total_leads_found ?? 0}
          change={`${overview?.weekly_change?.leads_found ?? 0}% this week`} icon="🔍" />
        <StatCard title="Messages Sent" value={overview?.messages_sent ?? 0}
          change={`${overview?.weekly_change?.messages_sent ?? 0}% this week`} icon="📨" />
        <StatCard title="Replies" value={overview?.total_replies ?? 0}
          change={`${overview?.weekly_change?.replies ?? 0}% this week`} icon="💬" />
        <StatCard title="Meetings Booked" value={overview?.meetings_booked ?? 0}
          change={`${overview?.weekly_change?.meetings ?? 0}% this week`} icon="📅" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Funnel Chart */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold mb-4">Conversion Funnel</h2>
          {funnel && <FunnelChart stages={funnel.stages} />}

          <div className="mt-4 pt-4 border-t border-gray-800">
            <h3 className="text-sm font-medium text-gray-400 mb-2">Conversion Rates</h3>
            <div className="grid grid-cols-2 gap-2 text-sm">
              {funnel?.conversion_rates && Object.entries(funnel.conversion_rates).map(([key, val]) => (
                <div key={key} className="flex justify-between">
                  <span className="text-gray-400">{key.replace(/_/g, ' ')}</span>
                  <span className="text-green-400">{val}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Daily Stats */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold mb-4">Daily Activity (14 days)</h2>
          <DailyStatsChart />
        </div>
      </div>

      {/* Activity Feed */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
        <h2 className="text-lg font-semibold mb-4">Recent Activity</h2>
        <div className="space-y-3">
          {[
            { time: '2 hours ago', text: 'Lead Priya Patel moved to Qualified', type: 'qualify' },
            { time: '4 hours ago', text: 'Outreach sent to Sarah Chen (Email)', type: 'sent' },
            { time: '1 day ago', text: 'James Thompson booked a meeting', type: 'booked' },
            { time: '2 days ago', text: 'Campaign "SaaS Consulting Firms - Europe" created', type: 'campaign' },
            { time: '3 days ago', text: 'Elena Rodriguez replied to outreach', type: 'reply' },
          ].map((item, i) => (
            <div key={i} className="flex items-start gap-3 text-sm">
              <span className="text-lg mt-0.5">
                {item.type === 'qualify' ? '✅' : item.type === 'sent' ? '📤' : item.type === 'booked' ? '📅' : item.type === 'reply' ? '💬' : '📋'}
              </span>
              <div className="flex-1">
                <p className="text-gray-300">{item.text}</p>
                <p className="text-xs text-gray-500">{item.time}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Credits Usage */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Credits Usage</h2>
          <span className="text-sm text-gray-400">{overview?.current_plan ?? 'Automated'} Plan</span>
        </div>
        <div className="flex items-center gap-4">
          <div className="flex-1 bg-gray-800 rounded-full h-4">
            <div className="bg-gradient-to-r from-blue-500 to-purple-600 h-4 rounded-full transition-all duration-500"
              style={{ width: `${overview ? (overview.credits_used / overview.credits_limit) * 100 : 0}%` }} />
          </div>
          <span className="text-sm text-gray-400 whitespace-nowrap">
            {overview?.credits_used ?? 0} / {overview?.credits_limit ?? 500} used
          </span>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, change, icon }) {
  const isPositive = !change.startsWith('-');
  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-5">
      <div className="flex items-center justify-between mb-2">
        <span className="text-2xl">{icon}</span>
      </div>
      <p className="text-3xl font-bold">{value?.toLocaleString() ?? 0}</p>
      <p className="text-sm text-gray-400 mt-1">{title}</p>
      <p className={`text-xs mt-1 ${isPositive ? 'text-green-400' : 'text-red-400'}`}>{change}</p>
    </div>
  );
}
