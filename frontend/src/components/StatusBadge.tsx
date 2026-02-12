"use client";

const STATUS_COLORS: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-800",
  processing: "bg-blue-100 text-blue-800",
  retrying: "bg-orange-100 text-orange-800",
  success: "bg-green-100 text-green-800",
  verified: "bg-emerald-100 text-emerald-800",
  failed: "bg-red-100 text-red-800",
  verification_failed: "bg-red-100 text-red-800",
  active: "bg-green-100 text-green-800",
  used: "bg-gray-100 text-gray-800",
  closed: "bg-gray-100 text-gray-600",
  expired: "bg-red-100 text-red-800",
};

export default function StatusBadge({ status }: { status: string }) {
  const color = STATUS_COLORS[status] || "bg-gray-100 text-gray-800";
  return (
    <span className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-medium ${color}`}>
      {status.replace("_", " ").toUpperCase()}
    </span>
  );
}
