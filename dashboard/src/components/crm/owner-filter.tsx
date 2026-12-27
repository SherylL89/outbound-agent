"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

export function OwnerFilter({
  owners,
  value,
  onChange,
}: {
  owners: string[];
  value: string;
  onChange: (value: string) => void;
}) {
  if (owners.length === 0) return null;

  return (
    <Select value={value} onValueChange={(v) => onChange(v ?? "all")}>
      <SelectTrigger className="w-[180px]">
        <SelectValue>{value === "all" ? "All owners" : value}</SelectValue>
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="all">All owners</SelectItem>
        {owners.map((o) => (
          <SelectItem key={o} value={o}>
            {o}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
