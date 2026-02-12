import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000/api",
  headers: { "Content-Type": "application/json" },
});

// ── Types ──────────────────────────────────────────────

export interface Product {
  id: string;
  wallester_product_id: string;
  name: string;
  currency: string;
  country_code: string | null;
  is_main: boolean;
  is_active: boolean;
}

export interface Account {
  id: string;
  wallester_account_id: string;
  wallester_product_id: string;
  currency: string;
  balance: number;
}

export interface Transaction {
  id: string;
  idempotency_key: string;
  amount: number;
  currency: string;
  status: string;
  retry_count: number;
  created_at: string;
  verified_amount: number | null;
  alert_sent: boolean;
}

export interface TransactionDetail extends Transaction {
  card_limit_amount: number;
  max_retries: number;
  error_message: string | null;
  wallester_transaction_id: string | null;
  verification_tolerance_met: boolean | null;
  card_last_4: string | null;
  updated_at: string;
}

export interface PaymentRequest {
  product_price: number;
  price_currency: string;
  country_code: string;
  service_provider: string;
  service_description?: string;
  idempotency_key?: string;
}

export interface PaymentResponse {
  transaction_id: string;
  idempotency_key: string;
  amount: number;
  currency: string;
  status: string;
  retry_count: number;
  verified_amount: number | null;
  verification_tolerance_met: boolean | null;
  card_last_4: string | null;
}

export interface Card {
  id: string;
  wallester_card_id: string;
  card_last_4: string;
  limit_amount: number;
  limit_currency: string;
  original_price: number;
  price_currency: string;
  status: string;
  expires_at: string;
  created_at: string;
  closed_at: string | null;
}

// ── Products ───────────────────────────────────────────

export const getProducts = () => api.get<Product[]>("/products/");

export const createPayoutProduct = (service_provider: string, country_code: string) =>
  api.post<Product>("/products/payout", { service_provider, country_code });

export const createMainProduct = (currency: string = "EUR") =>
  api.post<Product>("/products/main", { currency });

export const getProductAccounts = (productId: string) =>
  api.get<Account[]>(`/products/${productId}/accounts`);

// ── Payments ───────────────────────────────────────────

export const createPayment = (data: PaymentRequest) =>
  api.post<PaymentResponse>("/payments/", data);

export const getTransactions = () => api.get<Transaction[]>("/payments/");

export const getTransaction = (id: string) =>
  api.get<TransactionDetail>(`/payments/${id}`);

// ── Cards ──────────────────────────────────────────────

export const getCards = () => api.get<Card[]>("/cards/");

export const getCard = (id: string) => api.get<Card>(`/cards/${id}`);

// ── Health ─────────────────────────────────────────────

export const healthCheck = () => api.get("/health");

export default api;
