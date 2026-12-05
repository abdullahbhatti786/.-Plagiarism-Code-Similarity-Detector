def build_frequency_map(data):
    counts = {}
    for x in data:
        counts[x] = counts.get(x, 0) + 1
    return counts

def top_k_frequent(data, k):
    freq = build_frequency_map(data)
    buckets = [[] for _ in range(len(data) + 1)]
    for token, cnt in freq.items():
        buckets[cnt].append(token)
    ans = []
    for i in range(len(buckets) - 1, 0, -1):
        for item in sorted(buckets[i]):
            ans.append(item)
            if len(ans) == k:
                return ans
    return ans
