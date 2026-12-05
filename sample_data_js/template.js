export function parseLines(rawInput) {
  return rawInput
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
}

export function reportResult(label, score) {
  console.log(`${label}: ${score}`);
}
