/* Client for the LeadPulse scoring API. Scores come from the trained XGBoost model on the server.
   There is no local fallback on purpose: if the service is down the UI says so instead of
   showing invented numbers. */
export const BUDGETS = ["Under ₹20L", "₹20L–50L", "₹50L–1Cr", "Above ₹1Cr"];
export const SOURCES = ["Referral", "Website form", "Property portal", "Cold campaign"];
export const tier = (s) => (s >= 70 ? "hot" : s >= 40 ? "warm" : "cold");
export const TIER_NAME = { hot: "Hot", warm: "Warm", cold: "Cold" };
export const NEXT = {
  hot: "Call today. Engagement and budget both point to a buyer who is ready.",
  warm: "Send a personal follow-up this week and check for a reply in three days.",
  cold: "Keep in the nurture list. Revisit if they open an email or return to the site.",
};

const body = (l) => ({ industry: l.industry, budget: l.budget, source: l.source, days: l.days, open: l.open, pages: l.pages });

async function post(path, payload) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  if (!r.ok) throw new Error(`Scoring service returned ${r.status}`);
  return r.json();
}
export async function scoreLead(lead) {
  return post("/api/leads/score", body(lead));
}
export async function scoreLeads(leads) {
  return (await post("/api/leads/score-batch", { leads: leads.map(body) })).results;
}

export const SEED = [
  { id: 1, name: "Rohit Mehra", industry: "Real estate", budget: "Above ₹1Cr", source: "Referral", days: 2, open: 0.82, pages: 14 },
  { id: 2, name: "Anjali Verma", industry: "Finance", budget: "₹50L–1Cr", source: "Website form", days: 4, open: 0.66, pages: 9 },
  { id: 3, name: "Suresh Iyer", industry: "Real estate", budget: "₹50L–1Cr", source: "Property portal", days: 9, open: 0.4, pages: 6 },
  { id: 4, name: "Neha Kapoor", industry: "Finance", budget: "₹20L–50L", source: "Referral", days: 6, open: 0.55, pages: 7 },
  { id: 5, name: "Imran Sheikh", industry: "Real estate", budget: "₹20L–50L", source: "Website form", days: 15, open: 0.3, pages: 4 },
  { id: 6, name: "Pooja Nair", industry: "Finance", budget: "Under ₹20L", source: "Cold campaign", days: 24, open: 0.12, pages: 2 },
  { id: 7, name: "Karan Malhotra", industry: "Finance", budget: "Above ₹1Cr", source: "Website form", days: 11, open: 0.48, pages: 8 },
  { id: 8, name: "Deepa Rao", industry: "Real estate", budget: "Under ₹20L", source: "Cold campaign", days: 31, open: 0.05, pages: 1 },
];
