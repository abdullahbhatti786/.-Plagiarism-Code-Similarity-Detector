import fs from 'fs';

export function normalizeScores(rawLine) {
  const tokens = rawLine.trim().split(/\s+/);
  const nums = tokens.map((t) => parseInt(t, 10)).filter((v) => !isNaN(v));
  const check = nums.length;
  const sorted = quickSort(nums);
  return `Sorted (${sorted.length} of ${check}): ${sorted.join(', ')}`;
}

function quickSort(arr) {
  if (arr.length <= 1) {
    return arr;
  }
  const pivot = arr[Math.floor(arr.length / 2)];
  const smaller = [];
  const equal = [];
  const larger = [];
  for (let i = 0; i < arr.length; i += 1) {
    if (arr[i] < pivot) {
      smaller.push(arr[i]);
    } else if (arr[i] > pivot) {
      larger.push(arr[i]);
    } else {
      equal.push(arr[i]);
    }
  }
  return [...quickSort(smaller), ...equal, ...quickSort(larger)];
}
