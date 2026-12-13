export interface PipelineAccount {
  accountNumber: string;
  ownerName: string;
  address: string;
  zone: string;
  monthlyBillAmount: number; // INR
  dueDate: string; // ISO date string
  paymentStatus: "pending" | "paid" | "overdue";
  lastPaidDate: string | null;
  connectionType: "residential" | "commercial";
  meterReading: number; // current month kL
  paymentId?: string;
  orderId?: string;
}

export interface PaymentLog {
  accountNumber: string;
  orderId: string;
  paymentId: string;
  amount: number;
  currency: string;
  status: "captured" | "verified";
  timestamp: string;
}

/**
 * Pipeline accounts database (in-memory store).
 */
export const MOCK_ACCOUNTS: PipelineAccount[] = [
  {
    accountNumber: "KUWSDB-2024-00142",
    ownerName: "Suresh Rajan",
    address: "14/A, 3rd Cross, Shahapur, Belagavi - 590003",
    zone: "Shahapur",
    monthlyBillAmount: 480,
    dueDate: "2026-08-05",
    paymentStatus: "pending",
    lastPaidDate: "2026-07-03",
    connectionType: "residential",
    meterReading: 12.4,
  },
  {
    accountNumber: "KUWSDB-2024-00387",
    ownerName: "Meena Krishnamurthy",
    address: "27, 5th Main, Hanuman Nagar, Belagavi - 590014",
    zone: "Hanuman Nagar",
    monthlyBillAmount: 620,
    dueDate: "2026-08-07",
    paymentStatus: "pending",
    lastPaidDate: "2026-07-05",
    connectionType: "residential",
    meterReading: 18.2,
  },
  {
    accountNumber: "KUWSDB-2024-00519",
    ownerName: "Anil Kumar Sharma",
    address: "88, College Road, Shivaji Nagar, Belagavi - 590005",
    zone: "Shivaji Nagar",
    monthlyBillAmount: 1240,
    dueDate: "2026-07-28",
    paymentStatus: "overdue",
    lastPaidDate: "2026-06-01",
    connectionType: "commercial",
    meterReading: 38.6,
  },
  {
    accountNumber: "KUWSDB-2024-00673",
    ownerName: "Priya Venkatesh",
    address: "42, 8th Cross, Veerbhadra Nagar, Belagavi - 590016",
    zone: "Veerbhadra Nagar",
    monthlyBillAmount: 390,
    dueDate: "2026-08-10",
    paymentStatus: "pending",
    lastPaidDate: "2026-07-08",
    connectionType: "residential",
    meterReading: 9.8,
  },
  {
    accountNumber: "KUWSDB-2024-00821",
    ownerName: "Rajesh Nair",
    address: "7/1, 2nd Stage, Udyambag, Belagavi - 590002",
    zone: "Udyambag",
    monthlyBillAmount: 510,
    dueDate: "2026-08-03",
    paymentStatus: "paid",
    lastPaidDate: "2026-07-25",
    connectionType: "residential",
    meterReading: 14.1,
  },
  {
    accountNumber: "KUWSDB-2024-00945",
    ownerName: "Deepa Srinivas",
    address: "102, 1st Main, Vadgaon, Belagavi - 590018",
    zone: "Vadgaon",
    monthlyBillAmount: 455,
    dueDate: "2026-08-06",
    paymentStatus: "pending",
    lastPaidDate: "2026-07-04",
    connectionType: "residential",
    meterReading: 11.3,
  },
  {
    accountNumber: "KUWSDB-2024-01087",
    ownerName: "Mohammed Ismail",
    address: "56, Market Road, Tilakwadi, Belagavi - 590001",
    zone: "Tilakwadi",
    monthlyBillAmount: 2100,
    dueDate: "2026-07-30",
    paymentStatus: "overdue",
    lastPaidDate: "2026-05-28",
    connectionType: "commercial",
    meterReading: 67.4,
  },
  {
    accountNumber: "KUWSDB-2024-01204",
    ownerName: "Kavitha Reddy",
    address: "11, 4th Block, Maratha Colony, Belagavi - 590008",
    zone: "Maratha Colony",
    monthlyBillAmount: 530,
    dueDate: "2026-08-09",
    paymentStatus: "pending",
    lastPaidDate: "2026-07-07",
    connectionType: "residential",
    meterReading: 15.7,
  },
];

/** In-memory payment overrides & transaction log store */
const paymentOverrides = new Map<string, { status: "paid"; paymentId: string; orderId?: string; timestamp: string }>();
const paymentLogs: PaymentLog[] = [];

export function getAccount(accountNumber: string): PipelineAccount | null {
  const acc = MOCK_ACCOUNTS.find((a) => a.accountNumber === accountNumber);
  if (!acc) return null;
  const override = paymentOverrides.get(accountNumber);
  if (override) {
    return {
      ...acc,
      paymentStatus: "paid",
      lastPaidDate: override.timestamp.split("T")[0],
      paymentId: override.paymentId,
      orderId: override.orderId,
    };
  }
  return acc;
}

export function markAsPaid(
  accountNumber: string,
  paymentId: string,
  orderId?: string,
  amount?: number
): PaymentLog {
  const timestamp = new Date().toISOString();
  paymentOverrides.set(accountNumber, {
    status: "paid",
    paymentId,
    orderId,
    timestamp,
  });

  const acc = getAccount(accountNumber);
  const log: PaymentLog = {
    accountNumber,
    orderId: orderId || "order_direct",
    paymentId,
    amount: amount || acc?.monthlyBillAmount || 0,
    currency: "INR",
    status: "verified",
    timestamp,
  };
  paymentLogs.push(log);
  return log;
}

export function getAllAccounts(): PipelineAccount[] {
  return MOCK_ACCOUNTS.map((acc) => {
    const override = paymentOverrides.get(acc.accountNumber);
    if (override) {
      return {
        ...acc,
        paymentStatus: "paid",
        lastPaidDate: override.timestamp.split("T")[0],
        paymentId: override.paymentId,
        orderId: override.orderId,
      };
    }
    return acc;
  });
}

export function getPaymentLogs(): PaymentLog[] {
  return paymentLogs;
}
