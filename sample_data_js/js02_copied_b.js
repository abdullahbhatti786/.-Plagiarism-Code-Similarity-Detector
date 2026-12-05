import path from 'path';

function qSort(items) {
  if (items.length <= 1) {
    return items;
  }
  const midVal = items[Math.floor(items.length / 2)];
  const lowList = [];
  const sameList = [];
  const highList = [];
  for (let idx = 0; idx < items.length; idx += 1) {
    if (items[idx] < midVal) {
      lowList.push(items[idx]);
    } else if (items[idx] > midVal) {
      highList.push(items[idx]);
    } else {
      sameList.push(items[idx]);
    }
  }
  return [...qSort(lowList), ...sameList, ...qSort(highList)];
}

export function cleanGrades(lineText) {
  const parts = lineText.trim().split(/[,;]+/);
  const values = parts.map((p) => parseInt(p, 10)).filter((x) => !isNaN(x));
  const ordered = qSort(values);
  return `Output [${ordered.length}]: ${ordered.join(' | ')}`;
}
