"use client";

import { useEffect, useState } from "react";
import { getTransactions, getTransaction } from "@/services/api";
import type { Transaction, TransactionDetail } from "@/services/api";
import StatusBadge from "@/components/StatusBadge";

export default function TransactionsPage() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [selected, setSelected] = useState<TransactionDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getTransactions()
      .then((res) => setTransactions(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSelect = async (id: string) => {
    try {
      const res = await getTransaction(id);
      setSelected(res.data);
    } catch {
      // ignore
    }
  };

  if (loading) {
    return (
      <div className="text-gray-500 text-lg p-8">Loading transactions...</div>
    );
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Transactions</h1>

      <div className="flex gap-6">
        {/* Transaction List */}
        <div className="flex-1 bg-white rounded-xl shadow-sm border border-gray-100">
          {transactions.length === 0 ? (
            <div className="p-8 text-center text-gray-400">
              No transactions yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="text-left px-4 py-3 text-xs font-medium text-gray-500 uppercase">
                      ID
                    </th>
                    <th className="text-left px-4 py-3 text-xs font-medium text-gray-500 uppercase">
                      Amount
                    </th>
                    <th className="text-left px-4 py-3 text-xs font-medium text-gray-500 uppercase">
                      Status
                    </th>
                    <th className="text-left px-4 py-3 text-xs font-medium text-gray-500 uppercase">
                      Retries
                    </th>
                    <th className="text-left px-4 py-3 text-xs font-medium text-gray-500 uppercase">
                      Alert
                    </th>
                    <th className="text-left px-4 py-3 text-xs font-medium text-gray-500 uppercase">
                      Date
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {transactions.map((txn) => (
                    <tr
                      key={txn.id}
                      onClick={() => handleSelect(txn.id)}
                      className="hover:bg-blue-50 cursor-pointer"
                    >
                      <td className="px-4 py-3 text-sm font-mono text-gray-600">
                        {txn.id.slice(-8)}
                      </td>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900">
                        {txn.amount.toFixed(2)} {txn.currency}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge status={txn.status} />
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {txn.retry_count}
                      </td>
                      <td className="px-4 py-3 text-sm">
                        {txn.alert_sent ? (
                          <span className="text-red-600 font-medium">Sent</span>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-500">
                        {new Date(txn.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Detail Panel */}
        {selected && (
          <div className="w-96 bg-white rounded-xl shadow-sm border border-gray-100 p-6 self-start">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Transaction Detail
            </h2>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">Status</span>
                <StatusBadge status={selected.status} />
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Amount</span>
                <span className="font-medium">
                  {selected.amount.toFixed(2)} {selected.currency}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Card Limit</span>
                <span>
                  {selected.card_limit_amount.toFixed(2)} {selected.currency}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Card (last 4)</span>
                <span className="font-mono">
                  ****{selected.card_last_4 || "N/A"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Retries</span>
                <span>
                  {selected.retry_count} / {selected.max_retries}
                </span>
              </div>
              {selected.verified_amount !== null && (
                <div className="flex justify-between">
                  <span className="text-gray-500">Verified Amount</span>
                  <span>{selected.verified_amount.toFixed(2)}</span>
                </div>
              )}
              <div className="flex justify-between">
                <span className="text-gray-500">Verification</span>
                <span>
                  {selected.verification_tolerance_met === null
                    ? "Pending"
                    : selected.verification_tolerance_met
                    ? "Passed"
                    : "Failed"}
                </span>
              </div>
              {selected.error_message && (
                <div className="pt-2 border-t border-gray-100">
                  <p className="text-xs text-red-600">
                    Error: {selected.error_message}
                  </p>
                </div>
              )}
              <div className="pt-2 border-t border-gray-100 space-y-1">
                <p className="text-xs text-gray-400 font-mono break-all">
                  Txn ID: {selected.wallester_transaction_id || "—"}
                </p>
                <p className="text-xs text-gray-400 font-mono break-all">
                  Idempotency: {selected.idempotency_key}
                </p>
                <p className="text-xs text-gray-400">
                  Created: {new Date(selected.created_at).toLocaleString()}
                </p>
                <p className="text-xs text-gray-400">
                  Updated: {new Date(selected.updated_at).toLocaleString()}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
