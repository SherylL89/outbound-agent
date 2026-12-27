export function LoadError({ resource, retry }: { resource: string; retry: () => void }) {
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
      Failed to load {resource}.{" "}
      <button type="button" onClick={() => retry()} className="underline">Retry</button>
    </div>
  );
}
