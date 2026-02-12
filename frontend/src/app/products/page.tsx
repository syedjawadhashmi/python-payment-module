"use client";

import { useEffect, useState } from "react";
import {
  getProducts,
  createPayoutProduct,
  createMainProduct,
  getProductAccounts,
} from "@/services/api";
import type { Product, Account } from "@/services/api";

export default function ProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [accounts, setAccounts] = useState<Record<string, Account[]>>({});
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);

  // Form state
  const [formType, setFormType] = useState<"main" | "payout">("payout");
  const [serviceProvider, setServiceProvider] = useState("");
  const [countryCode, setCountryCode] = useState("");
  const [mainCurrency, setMainCurrency] = useState("EUR");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadProducts = async () => {
    try {
      const res = await getProducts();
      setProducts(res.data);
      const accs: Record<string, Account[]> = {};
      for (const p of res.data) {
        try {
          const accRes = await getProductAccounts(p.id);
          accs[p.id] = accRes.data;
        } catch {
          accs[p.id] = [];
        }
      }
      setAccounts(accs);
    } catch {
      // API not running
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, []);

  const handleCreate = async () => {
    setError("");
    setSuccess("");
    setCreating(true);

    try {
      if (formType === "main") {
        await createMainProduct(mainCurrency);
        setSuccess("Main product created successfully!");
      } else {
        if (!serviceProvider || !countryCode) {
          setError("Service provider and country code are required.");
          setCreating(false);
          return;
        }
        await createPayoutProduct(serviceProvider, countryCode);
        setSuccess(`Payout product created for ${serviceProvider} (${countryCode})!`);
      }
      setServiceProvider("");
      setCountryCode("");
      await loadProducts();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to create product";
      setError(msg);
    } finally {
      setCreating(false);
    }
  };

  if (loading) {
    return <div className="text-gray-500 text-lg p-8">Loading products...</div>;
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">
        Wallester Products
      </h1>

      {/* Create Product Form */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-8">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Create Product
        </h2>

        <div className="flex gap-4 mb-4">
          <button
            onClick={() => setFormType("main")}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              formType === "main"
                ? "bg-blue-600 text-white"
                : "bg-gray-100 text-gray-700 hover:bg-gray-200"
            }`}
          >
            Main (Top-Up)
          </button>
          <button
            onClick={() => setFormType("payout")}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              formType === "payout"
                ? "bg-blue-600 text-white"
                : "bg-gray-100 text-gray-700 hover:bg-gray-200"
            }`}
          >
            Payout
          </button>
        </div>

        {formType === "main" ? (
          <div className="flex gap-4 items-end">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Currency
              </label>
              <select
                value={mainCurrency}
                onChange={(e) => setMainCurrency(e.target.value)}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
              >
                <option value="EUR">EUR</option>
                <option value="USD">USD</option>
                <option value="GBP">GBP</option>
              </select>
            </div>
            <button
              onClick={handleCreate}
              disabled={creating}
              className="bg-blue-600 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {creating ? "Creating..." : "Create Main Product"}
            </button>
          </div>
        ) : (
          <div className="flex gap-4 items-end">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Service Provider
              </label>
              <input
                type="text"
                value={serviceProvider}
                onChange={(e) => setServiceProvider(e.target.value)}
                placeholder="e.g. Netflix"
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Country Code
              </label>
              <select
                value={countryCode}
                onChange={(e) => setCountryCode(e.target.value)}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900"
              >
                <option value="">Select...</option>
                <option value="HU">HU (HUF)</option>
                <option value="DE">DE (EUR)</option>
                <option value="AT">AT (EUR)</option>
                <option value="FR">FR (EUR)</option>
                <option value="CH">CH (CHF)</option>
                <option value="BG">BG (EUR override)</option>
                <option value="PL">PL (PLN)</option>
                <option value="CZ">CZ (CZK)</option>
                <option value="RO">RO (RON)</option>
                <option value="HR">HR (EUR)</option>
              </select>
            </div>
            <button
              onClick={handleCreate}
              disabled={creating}
              className="bg-blue-600 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {creating ? "Creating..." : "Create Payout Product"}
            </button>
          </div>
        )}

        {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        {success && <p className="mt-3 text-sm text-green-600">{success}</p>}
      </div>

      {/* Products List */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {products.map((product) => (
          <div
            key={product.id}
            className="bg-white rounded-xl shadow-sm border border-gray-100 p-6"
          >
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-gray-900">{product.name}</h3>
              <span
                className={`text-xs px-2 py-1 rounded-full font-medium ${
                  product.is_main
                    ? "bg-purple-100 text-purple-800"
                    : "bg-blue-100 text-blue-800"
                }`}
              >
                {product.is_main ? "MAIN" : "PAYOUT"}
              </span>
            </div>
            <div className="text-sm text-gray-600 space-y-1">
              <p>
                Currency: <span className="font-medium">{product.currency}</span>
              </p>
              {product.country_code && (
                <p>
                  Country:{" "}
                  <span className="font-medium">{product.country_code}</span>
                </p>
              )}
              <p className="font-mono text-xs text-gray-400">
                ID: {product.wallester_product_id}
              </p>
            </div>
            {accounts[product.id] && accounts[product.id].length > 0 && (
              <div className="mt-4 pt-3 border-t border-gray-100">
                <p className="text-xs font-medium text-gray-500 mb-2">
                  ACCOUNTS
                </p>
                {accounts[product.id].map((acc) => (
                  <div key={acc.id} className="text-sm text-gray-600">
                    {acc.currency} — Balance: {acc.balance.toFixed(2)}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {products.length === 0 && (
          <div className="col-span-2 text-center py-12 text-gray-400">
            No products yet. Create a Main product first, then payout products.
          </div>
        )}
      </div>
    </div>
  );
}
