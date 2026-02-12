"use client";

import { useEffect, useState } from "react";
import { getCards } from "@/services/api";
import type { Card } from "@/services/api";
import StatusBadge from "@/components/StatusBadge";

export default function CardsPage() {
  const [cards, setCards] = useState<Card[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getCards()
      .then((res) => setCards(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-gray-500 text-lg p-8">Loading cards...</div>;
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">
        Virtual Cards
      </h1>
      <p className="text-sm text-gray-500 mb-6">
        One-time disposable cards generated per payment. Full card numbers are never stored — only last 4 digits and IDs for traceability.
      </p>

      {cards.length === 0 ? (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8 text-center text-gray-400">
          No cards generated yet. Cards are created automatically when you make a payment.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {cards.map((card) => (
            <div
              key={card.id}
              className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden"
            >
              {/* Card visual header */}
              <div className="bg-gradient-to-r from-gray-800 to-gray-900 text-white p-5">
                <div className="flex items-center justify-between mb-4">
                  <span className="text-xs text-gray-400 uppercase tracking-wider">
                    Virtual Card
                  </span>
                  <StatusBadge status={card.status} />
                </div>
                <div className="text-xl font-mono tracking-widest mb-3">
                  **** **** **** {card.card_last_4}
                </div>
                <div className="flex justify-between text-xs text-gray-400">
                  <span>
                    Limit: {card.limit_amount.toFixed(2)} {card.limit_currency}
                  </span>
                  <span>
                    Expires:{" "}
                    {new Date(card.expires_at).toLocaleDateString()}
                  </span>
                </div>
              </div>

              {/* Card details */}
              <div className="p-4 space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-500">Original Price</span>
                  <span className="font-medium text-gray-900">
                    {card.original_price.toFixed(2)} {card.price_currency}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Card Limit (+20%)</span>
                  <span className="font-medium text-gray-900">
                    {card.limit_amount.toFixed(2)} {card.limit_currency}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Created</span>
                  <span className="text-gray-600">
                    {new Date(card.created_at).toLocaleString()}
                  </span>
                </div>
                {card.closed_at && (
                  <div className="flex justify-between">
                    <span className="text-gray-500">Closed</span>
                    <span className="text-gray-600">
                      {new Date(card.closed_at).toLocaleString()}
                    </span>
                  </div>
                )}
                <div className="pt-2 border-t border-gray-100">
                  <p className="text-xs text-gray-400 font-mono break-all">
                    Card ID: {card.wallester_card_id}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
