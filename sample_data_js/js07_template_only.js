export function parseLines(text) {
  return text
    .split('\n')
    .map((row) => row.trim())
    .filter((row) => row.length > 0);
}

export function reportResult(title, val) {
  console.log(`${title}: ${val}`);
}
