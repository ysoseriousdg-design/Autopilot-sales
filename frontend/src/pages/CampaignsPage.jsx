import { useState, useEffect } from 'react';
import { api } from '../lib/api';

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.listCampaigns().then((res) => {
      if (res) setCampaigns(res.campaigns);
      setLoading(false);
    });
  }, []);

  if (loading) return <div className="text-center py-12 text-gray-500">Loading campaigns...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Campaigns</h1>
        <button onClick={() => setShowCreate(true)}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium transition-colors">
          + New Campaign
        </button>
      </div>

      {/* Campaign Cards */}
      <div className="grid gap-4">
        {campaigns.length === 0 ? (
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-12 text-center text-gray-500 text-sm">
            No campaigns yet. Click "New Campaign" to create your first one.
          </div>
        ) : campaigns.map((camp) => (
          <div key={camp.id} className="bg-gray-900 rounded-xl border border-gray-800 p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <div className="flex items-center gap-3">
                  <h3 className="text-lg font-semibold">{camp.name}</h3>
                  <StatusBadge status={camp.status} />
                </div>
                <p className="text-sm text-gray-400 mt-1">{camp.description}</p>
              </div>
              <div className="flex gap-2">
                {camp.status === 'active' && (
                  <button onClick={() => api.updateCampaign(camp.id, { status: 'paused' })}
                    className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 rounded-lg text-xs font-medium">
                    Pause
                  </button>
                )}
                {camp.status === 'paused' && (
                  <button onClick={() => api.updateCampaign(camp.id, { status: 'active' })}
                    className="px-3 py-1.5 bg-green-700 hover:bg-green-600 rounded-lg text-xs font-medium">
                    Resume
                  </button>
                )}
              </div>
            </div>

            {/* Campaign Stats */}
            <div className="grid grid-cols-5 gap-4">
              <CampStat label="Leads Found" value={camp.stats?.leads_found} color="text-blue-400" />
              <CampStat label="Qualified" value={camp.stats?.qualified} color="text-purple-400" />
              <CampStat label="Contacted" value={camp.stats?.contacted} color="text-pink-400" />
              <CampStat label="Replied" value={camp.stats?.replied} color="text-amber-400" />
              <CampStat label="Meetings" value={camp.stats?.meetings} color="text-emerald-400" />
            </div>

            {/* ICP Summary */}
            <div className="mt-4 pt-4 border-t border-gray-800">
              <div className="flex flex-wrap gap-2">
                {camp.icp_details?.industries?.map((ind) => (
                  <span key={ind} className="px-2 py-0.5 bg-gray-800 rounded text-xs text-gray-300">
                    {ind}
                  </span>
                ))}
                {camp.icp_details?.locations?.map((loc) => (
                  <span key={loc} className="px-2 py-0.5 bg-gray-800 rounded text-xs text-gray-300">
                    {loc}
                  </span>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Create Campaign Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50" onClick={() => setShowCreate(false)}>
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-6 max-w-lg w-full mx-4" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-lg font-semibold mb-4">New Campaign</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1">Campaign Name</label>
                <input type="text" className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm"
                  placeholder="e.g., SEO Agency Outreach" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Description</label>
                <textarea className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm"
                  rows="2" placeholder="Campaign goals and notes..." />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Target Industries</label>
                <input type="text" className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm"
                  placeholder="Software Development, Marketing, Consulting..." />
              </div>
              <div className="flex gap-2">
                <button onClick={() => setShowCreate(false)}
                  className="flex-1 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm font-medium">
                  Cancel
                </button>
                <button onClick={() => { setShowCreate(false); }}
                  className="flex-1 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium">
                  Create Campaign
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function StatusBadge({ status }) {
  const colors = { draft: 'bg-gray-700', active: 'bg-green-700', paused: 'bg-amber-700', completed: 'bg-blue-700' };
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs text-white ${colors[status] || 'bg-gray-700'}`}>
      {status}
    </span>
  );
}

function CampStat({ label, value, color }) {
  return (
    <div className="text-center">
      <p className={`text-xl font-bold ${color}`}>{value ?? 0}</p>
      <p className="text-xs text-gray-500">{label}</p>
    </div>
  );
}
