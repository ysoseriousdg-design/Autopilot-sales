import { useState, useEffect } from 'react';
import { api } from '../lib/api';

export default function BillingPage() {
  const [usage, setUsage] = useState(null);

  useEffect(() => {
    api.getUsage().then((u) => {
      if (u) setUsage(u);
    });
  }, []);

  const handleSubscribe = async (plan) => {
    const priceId = plan === 'scale' ? 'price_scale_2500' : 'price_auto_500';
    const res = await api.createCheckoutSession(priceId);
    if (res?.url) window.location.href = res.url;
  };

  const handlePortal = async () => {
    const res = await api.getPortal();
    if (res?.url) window.location.href = res.url;
  };

  const handleTopUp = async () => {
    const res = await api.topUp(500);
    if (res?.payment_url) window.location.href = res.payment_url;
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Billing & Plan</h1>

      {/* Current Usage */}
      {usage && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Current Plan: {usage.plan?.name}</h2>
            <button onClick={handlePortal}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm font-medium transition-colors">
              Manage Subscription
            </button>
          </div>
          <div className="flex items-center gap-4 mb-6">
            <div className="flex-1 bg-gray-800 rounded-full h-4">
              <div className="bg-gradient-to-r from-blue-500 to-purple-600 h-4 rounded-full transition-all"
                style={{ width: `${usage.credits?.percentage_used ?? 0}%` }} />
            </div>
            <span className="text-sm text-gray-400 whitespace-nowrap">
              {usage.credits?.used ?? 0} / {usage.credits?.total ?? 0} ({usage.credits?.percentage_used ?? 0}%)
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-gray-800/50 rounded-lg p-4">
              <p className="text-xs text-gray-400 mb-1">Cost per Lead</p>
              <p className="text-xl font-bold">${usage.cost_metrics?.cost_per_lead?.toFixed(2)}</p>
            </div>
            <div className="bg-gray-800/50 rounded-lg p-4">
              <p className="text-xs text-gray-400 mb-1">Cost per Meeting</p>
              <p className="text-xl font-bold">${usage.cost_metrics?.cost_per_meeting?.toFixed(2)}</p>
            </div>
            <div className="bg-gray-800/50 rounded-lg p-4">
              <p className="text-xs text-gray-400 mb-1">Monthly Spend</p>
              <p className="text-xl font-bold">${usage.cost_metrics?.monthly_spend?.toFixed(2)}</p>
            </div>
          </div>

          {usage.credits?.remaining < 500 && (
            <div className="mt-4 p-3 bg-yellow-900/30 border border-yellow-700/50 rounded-lg flex items-center justify-between">
              <span className="text-sm text-yellow-300">Running low on credits ({usage.credits.remaining} remaining)</span>
              <button onClick={handleTopUp}
                className="px-3 py-1.5 bg-yellow-600 hover:bg-yellow-700 rounded-lg text-xs font-medium">
                Buy 500 more - $250
              </button>
            </div>
          )}
        </div>
      )}

      {/* Usage Breakdown */}
      {usage?.usage_breakdown && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold mb-4">Usage Breakdown</h2>
          <div className="space-y-3">
            {usage.usage_breakdown.map((item) => (
              <div key={item.category}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-gray-300">{item.category}</span>
                  <span className="text-gray-400">{item.credits} credits ({item.percentage}%)</span>
                </div>
                <div className="bg-gray-800 rounded-full h-2">
                  <div className="bg-blue-600 h-2 rounded-full" style={{ width: `${item.percentage}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Plan Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <PlanCard
          name="Automated"
          price="$99"
          credits="500"
          features={[
            '500 outreach credits/month',
            'AI lead discovery & qualification',
            'Personalized email outreach',
            'Reply detection & monitoring',
            'Basic analytics dashboard',
          ]}
          popular={false}
          onSubscribe={() => handleSubscribe('automated')}
        />
        <PlanCard
          name="Scale"
          price="$249"
          credits="2,500"
          features={[
            '2,500 outreach credits/month',
            'Everything in Automated',
            'Multi-channel (Email + LinkedIn)',
            'Priority email support',
            'Advanced analytics & heatmaps',
            'Custom ICP & campaign settings',
          ]}
          popular={true}
          onSubscribe={() => handleSubscribe('scale')}
        />
      </div>
    </div>
  );
}

function PlanCard({ name, price, credits, features, popular, onSubscribe }) {
  return (
    <div className={`relative bg-gray-900 rounded-xl border p-6 ${
      popular ? 'border-blue-500/50 ring-1 ring-blue-500/20' : 'border-gray-800'
    }`}>
      {popular && (
        <span className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-1 bg-blue-600 text-xs font-medium rounded-full">
          Most Popular
        </span>
      )}
      <h3 className="text-lg font-semibold mb-2">{name}</h3>
      <div className="flex items-baseline gap-1 mb-4">
        <span className="text-4xl font-bold">{price}</span>
        <span className="text-gray-400">/month</span>
      </div>
      <p className="text-sm text-gray-400 mb-6">{credits} monthly credits</p>
      <ul className="space-y-3">
        {features.map((feature) => (
          <li key={feature} className="flex items-center gap-2 text-sm">
            <span className="text-green-400">✓</span>
            {feature}
          </li>
        ))}
      </ul>
      <button onClick={onSubscribe}
        className={`mt-6 w-full py-2.5 rounded-lg text-sm font-medium transition-colors ${
          popular ? 'bg-blue-600 hover:bg-blue-700' : 'bg-gray-800 hover:bg-gray-700'
        }`}
      >
        {popular ? 'Subscribe Now' : 'Get Started'}
      </button>
    </div>
  );
}
