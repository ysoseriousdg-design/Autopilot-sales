import { useState, useEffect } from 'react';
import { api } from '../lib/api';

const STATUS_COLORS = {
  discovered: 'bg-gray-600',
  qualified: 'bg-purple-600',
  contacted: 'bg-pink-600',
  replied: 'bg-amber-600',
  booked: 'bg-emerald-600',
  rejected: 'bg-red-600',
};

export default function LeadManagementPage() {
  const [leads, setLeads] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [viewing, setViewing] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = {};
    if (statusFilter) params.status = statusFilter;
    api.listLeads(params).then((res) => {
      if (res) setLeads(res.leads);
      setLoading(false);
    });
  }, [statusFilter]);

  if (loading) return <div className="text-center py-12 text-gray-500">Loading leads...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Lead Management</h1>
        <div className="flex gap-2">
          {['', 'discovered', 'qualified', 'contacted', 'replied', 'booked'].map((s) => (
            <button key={s || 'all'}
              onClick={() => setStatusFilter(s)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                statusFilter === s ? 'bg-blue-600 text-white' : 'bg-gray-800 text-gray-400 hover:text-gray-200'
              }`}
            >
              {s || 'All'}
            </button>
          ))}
        </div>
      </div>

      <div className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-800 text-gray-400 text-left">
              <th className="px-4 py-3 font-medium">Name</th>
              <th className="px-4 py-3 font-medium">Company</th>
              <th className="px-4 py-3 font-medium">Title</th>
              <th className="px-4 py-3 font-medium">Score</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Source</th>
              <th className="px-4 py-3 font-medium">Actions</th>
            </tr>
          </thead>
          <tbody>
            {leads.length === 0 ? (
              <tr><td colSpan="7" className="text-center py-12 text-gray-500">No leads found</td></tr>
            ) : leads.map((lead) => (
              <tr key={lead.id} className="border-b border-gray-800/50 hover:bg-gray-800/30">
                <td className="px-4 py-3">
                  <span className="text-gray-200 font-medium">{lead.first_name} {lead.last_name}</span>
                  <div className="text-xs text-gray-500">{lead.email}</div>
                </td>
                <td className="px-4 py-3 text-gray-300">{lead.company_name}</td>
                <td className="px-4 py-3 text-gray-300">{lead.job_title}</td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="flex-1 bg-gray-800 rounded-full h-1.5 w-16">
                      <div className={`h-1.5 rounded-full ${lead.icp_match_score >= 70 ? 'bg-green-500' : 'bg-red-500'}`}
                        style={{ width: `${lead.icp_match_score}%` }} />
                    </div>
                    <span className="text-xs text-gray-400">{lead.icp_match_score}</span>
                  </div>
                </td>
                <td className="px-4 py-3">
                  <span className={`px-2 py-0.5 rounded-full text-xs text-white ${STATUS_COLORS[lead.status] || 'bg-gray-600'}`}>
                    {lead.status}
                  </span>
                </td>
                <td className="px-4 py-3 text-xs text-gray-400">{lead.source}</td>
                <td className="px-4 py-3">
                  <button onClick={() => setViewing(lead)}
                    className="text-blue-400 hover:text-blue-300 text-xs font-medium">
                    View
                  </button>
                  {lead.status === 'qualified' && (
                    <button onClick={() => api.approveLead(lead.id).then(() => setStatusFilter('qualified'))}
                      className="ml-2 text-green-400 hover:text-green-300 text-xs font-medium">
                      Approve
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Lead Detail Modal */}
      {viewing && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50" onClick={() => setViewing(null)}>
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-6 max-w-lg w-full mx-4" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold">{viewing.first_name} {viewing.last_name}</h3>
              <button onClick={() => setViewing(null)} className="text-gray-400 hover:text-gray-200">✕</button>
            </div>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between"><span className="text-gray-400">Email</span><span>{viewing.email}</span></div>
              <div className="flex justify-between"><span className="text-gray-400">Company</span><span>{viewing.company_name}</span></div>
              <div className="flex justify-between"><span className="text-gray-400">Title</span><span>{viewing.job_title}</span></div>
              <div className="flex justify-between"><span className="text-gray-400">ICP Score</span><span className={viewing.icp_match_score >= 70 ? 'text-green-400' : 'text-red-400'}>{viewing.icp_match_score}/100</span></div>
              <div className="flex justify-between"><span className="text-gray-400">Status</span><span className="capitalize">{viewing.status}</span></div>
              <div className="pt-3 border-t border-gray-800">
                <p className="text-gray-400 mb-1">Research Summary</p>
                <p className="text-gray-300">{viewing.research_summary}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
