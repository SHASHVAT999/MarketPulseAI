import { HomeData } from "@/types/home";

export const mockHomeData: HomeData = {
  activities: [
    { id: "1", text: "RBI unexpectedly increased repo rate", href: "/events/rbi-repo-rate" },
    { id: "2", text: "HAL won ₹8,000 Cr defence contract", href: "/events/hal-contract" },
    { id: "3", text: "2 companies in My Market were affected", href: "/my-market" },
    { id: "4", text: "1 prediction has now been validated", href: "/intelligence" },
  ],
  activitySummary: {
    majorEvents: 3,
    holdingsAffected: 2,
    predictionsConfirmed: 1,
    highImpactEvents: 1,
  },
  biggestStory: {
    id: "bs1",
    title: "Apple Announces New AI Integration Across Ecosystem",
    priority: "HIGH",
    confidenceScore: 95,
    publishedAt: "1 hour ago",
    affectedCompanies: ["AAPL", "GOOGL", "MSFT"],
    href: "/analysis/bs1"
  },
  attentionEvents: [
    {
      id: "e1",
      title: "RBI unexpectedly raises repo rate",
      priority: "HIGH",
      confidenceScore: 84,
      publishedAt: "24 min ago",
      affectedCompanies: ["HDFC", "ICICI", "Kotak"],
      href: "/events/e1"
    },
    {
      id: "e2",
      title: "Tech sector faces new regulatory scrutiny",
      priority: "MEDIUM",
      confidenceScore: 72,
      publishedAt: "2 hours ago",
      affectedCompanies: ["Infosys", "TCS", "Wipro"],
      href: "/events/e2"
    }
  ],
  marketSnapshot: {
    overnight: [
      "Oil +5%",
      "US Futures Positive",
      "RBI Announcement",
      "Fed Minutes Released"
    ],
    today: [
      "Infosys Earnings",
      "CPI Data",
      "RBI Governor Speech"
    ]
  },
  myMarket: [
    {
      id: "c1",
      name: "Reliance Industries",
      ticker: "RELIANCE",
      statusGroup: "Needs Attention",
      href: "/company/c1"
    },
    {
      id: "c2",
      name: "TCS",
      ticker: "TCS",
      statusGroup: "Recent Updates",
      href: "/company/c2"
    },
    {
      id: "c3",
      name: "HDFC Bank",
      ticker: "HDFCBANK",
      statusGroup: "No Major Changes",
      href: "/company/c3"
    }
  ],
  marketIntel: [], // Now populated from API
  todayEvents: []  // Now populated from API
};

export const fetchMockHomeData = async (): Promise<HomeData> => {
  // Simulate network delay
  return new Promise((resolve) => {
    setTimeout(() => {
      resolve(mockHomeData);
    }, 1500);
  });
};
