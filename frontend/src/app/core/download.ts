export function downloadBlob(
  response: { body: Blob | null; headers: { get(name: string): string | null } },
  fallbackName: string,
): void {
  const blob = response.body;
  if (!blob) return;
  const disposition = response.headers.get('content-disposition');
  const match = disposition?.match(/filename="?([^"]+)"?/);
  const filename = match?.[1] ?? fallbackName;
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  window.URL.revokeObjectURL(url);
}
