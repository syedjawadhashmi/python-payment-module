"use client";

import { useState, useEffect } from "react";
import { createPayment, getProducts } from "@/services/api";
import type { Product, PaymentResponse } from "@/services/api";
import StatusBadge from "@/components/StatusBadge";

export default function NewPaymentPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<PaymentResponse | null>(null);
  const [error, setError] = useState("");

  // Form
  const [productPrice, setProductPrice] = useState("");
  const [priceCurrency, setPriceCurrency] = useState("EUR");
  const [countryCode, setCountryCode] = useState("");
  const [serviceProvider, setServiceProvider] = useState("");
  const [description, setDescription] = useState("");

  useEffect(() => {
    getProducts()
      .then((res) => {
        setProducts(res.data.filter((p) => !p.is_main));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setResult(null);
    setSubmitting(true);

    try {
      const res = await createPayment({
        product_price: parseFloat(productPrice),
        price_currency: priceCurrency,
        country_code: countryCode,
        service_provider: serviceProvider,
        service_description: description,
      });
      setResult(res.data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Payment failed";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="text-gray-500 text-lg p-8">Loading...</div>;
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">New Payment</h1>

      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 space-y-5"
      >
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Product Price
            </label>
            <input
              type="number"
              step="0.01"
              required
              value={productPrice}
              onChange={(e) => setProductPrice(e.target.value)}
              placeholder="100.00"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Price Currency
            </label>
            <select
              value={priceCurrency}
              onChange={(e) => setPriceCurrency(e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
            >
              <option value="EUR">EUR</option>
              <option value="USD">USD</option>
              <option value="GBP">GBP</option>
              <option value="HUF">HUF</option>
              <option value="CHF">CHF</option>
              <option value="PLN">PLN</option>
              <option value="CZK">CZK</option>
              <option value="RON">RON</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Service Provider
          </label>
          <input
            type="text"
            required
            value={serviceProvider}
            onChange={(e) => setServiceProvider(e.target.value)}
            placeholder="e.g. Netflix"
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Country Code
          </label>
          <select
            required
            value={countryCode}
            onChange={(e) => setCountryCode(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
          >
            <option value="">Select country...</option>
            {products.map((p) => (
              <option key={p.id} value={p.country_code || ""}>
                {p.name} — {p.country_code} ({p.currency})
              </option>
            ))}
          </select>
          {products.length === 0 && (
            <p className="text-xs text-red-500 mt-1">
              No payout products found. Create one first on the Products page.
            </p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Description (optional)
          </label>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Monthly subscription"
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
          />
        </div>

        <button
          type="submit"
          disabled={submitting || products.length === 0}
          className="w-full bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {submitting ? "Processing Payment..." : "Execute Payment"}
        </button>

        {submitting && (
          <div className="text-center text-sm text-gray-500">
            Generating virtual card, transferring funds, executing payment...
          </div>
        )}
      </form>

      {/* Result */}
      {result && (
        <div className="mt-6 bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Payment Result
          </h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-500">Status</span>
              <StatusBadge status={result.status} />
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Amount</span>
              <span className="font-medium text-gray-900">
                {result.amount.toFixed(2)} {result.currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Card (last 4)</span>
              <span className="font-mono text-gray-900">
                ****{result.card_last_4 || "N/A"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Retries</span>
              <span className="text-gray-900">{result.retry_count}</span>
            </div>
            {result.verified_amount !== null && (
              <div className="flex justify-between">
                <span className="text-gray-500">Verified Amount</span>
                <span className="text-gray-900">
                  {result.verified_amount.toFixed(2)} {result.currency}
                </span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-gray-500">Verification</span>
              <span className="text-gray-900">
                {result.verification_tolerance_met === null
                  ? "Pending"
                  : result.verification_tolerance_met
                  ? "Passed"
                  : "Failed"}
              </span>
            </div>
            <div className="pt-2 border-t border-gray-100">
              <p className="text-xs text-gray-400 font-mono">
                Transaction: {result.transaction_id}
              </p>
              <p className="text-xs text-gray-400 font-mono">
                Idempotency: {result.idempotency_key}
              </p>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div className="mt-6 bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">
          {error}
        </div>
      )}
    </div>
  );
}
