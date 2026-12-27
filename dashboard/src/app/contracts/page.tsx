"use client";

import { useState } from "react";
import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Contract } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { CONTRACT_STATES } from "@/lib/constants";
import Link from "next/link";

const STATE_COLORS: Record<string, string> = {
  draft: "bg-gray-100 text-gray-800",
  sent: "bg-blue-100 text-blue-800",
  viewed: "bg-yellow-100 text-yellow-800",
  signed: "bg-green-100 text-green-800",
  verified: "bg-emerald-100 text-emerald-800",
  expired: "bg-red-100 text-red-800",
};

function fmt(d: string | null) {
  if (!d) return "—";
  return new Date(d).toLocaleDateString();
}

function fmtCurrency(amount: number | null, currency: string) {
  if (amount == null) return "—";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
  }).format(amount);
}

export default function ContractsPage() {
  // We need a creator-agnostic endpoint; use a simple list from tracker
  const { data, isLoading } = useSWR<{ rows: Contract[] }>(
    "/api/tracker/rows/contract",
    fetcher,
  );

  const contracts = data?.rows || (Array.isArray(data) ? data : []);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Contracts</h1>
          <p className="mt-1 text-sm text-muted-foreground">Monitor the contract pipeline from draft to signed.</p>
        </div>
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-16 w-full rounded-md" />
          ))}
        </div>
      </div>
    );
  }

  // Pipeline visualization: group by status
  const pipeline = CONTRACT_STATES.map((state) => ({
    state,
    items: contracts.filter((c: Contract) => c.status === state),
  }));

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Contracts</h2>

      {/* Pipeline overview */}
      <div className="flex gap-2">
        {pipeline.map(({ state, items }) => (
          <Card key={state} className="flex-1">
            <CardContent className="pt-4 text-center">
              <div className="text-2xl font-bold">{items.length}</div>
              <Badge className={STATE_COLORS[state] || "bg-gray-100 text-gray-800"}>
                {state}
              </Badge>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Full list */}
      {contracts.length === 0 ? (
        <Card>
          <CardContent className="pt-6">
            <p className="text-sm text-muted-foreground">No contracts yet</p>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>All Contracts</CardTitle>
          </CardHeader>
          <CardContent>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-muted-foreground">
                  <th className="pb-2 font-medium">Creator</th>
                  <th className="pb-2 font-medium">Kind</th>
                  <th className="pb-2 font-medium">Status</th>
                  <th className="pb-2 font-medium">Amount</th>
                  <th className="pb-2 font-medium">Sent</th>
                  <th className="pb-2 font-medium">Signed</th>
                  <th className="pb-2 font-medium">Verified</th>
                  <th className="pb-2 font-medium">Nudges</th>
                </tr>
              </thead>
              <tbody>
                {contracts.map((c: Contract) => (
                  <tr key={c.id} className="border-b last:border-0">
                    <td className="py-2 font-medium">
                      <Link
                        href={`/creators/${c.creator}`}
                        className="hover:underline"
                      >
                        {c.creator}
                      </Link>
                    </td>
                    <td className="py-2">
                      <Badge variant="outline">{c.kind}</Badge>
                    </td>
                    <td className="py-2">
                      <Badge
                        className={
                          STATE_COLORS[c.status] || "bg-gray-100 text-gray-800"
                        }
                      >
                        {c.status}
                      </Badge>
                    </td>
                    <td className="py-2">
                      {fmtCurrency(c.amount, c.currency)}
                    </td>
                    <td className="py-2 text-muted-foreground">
                      {fmt(c.sent_at)}
                    </td>
                    <td className="py-2 text-muted-foreground">
                      {fmt(c.signed_at)}
                    </td>
                    <td className="py-2 text-muted-foreground">
                      {fmt(c.verified_at)}
                    </td>
                    <td className="py-2 text-center">{c.nudge_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
