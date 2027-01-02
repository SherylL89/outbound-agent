import { parse } from "csv-parse/browser/esm/sync";

export interface ParsedContact {
  name: string;
  email: string;
  batch: string;
}

export function parseCSV(text: string): ParsedContact[] {
  const [header, ...rows]: string[][] = parse(text, {
    bom: true,
    trim: true,
    skip_empty_lines: true,
    relax_column_count_less: true,
  });
  if (!header) return [];
  const columns = header.map((value) => value.trim().toLowerCase());
  const name = columns.indexOf("name");
  const email = columns.indexOf("email");
  const batch = columns.indexOf("batch");
  if (name < 0 || email < 0) return [];

  return rows.flatMap((row) => {
    const contact = {
      name: row[name]?.trim(),
      email: row[email]?.trim(),
      batch: row[batch]?.trim() || "import",
    };
    return contact.name && contact.email ? [contact] : [];
  });
}
