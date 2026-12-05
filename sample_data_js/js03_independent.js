class BoundedCache {
  constructor(limit = 32) {
    this.limit = limit;
    this.store = new Map();
  }

  get(key) {
    if (!this.store.has(key)) {
      return null;
    }
    const val = this.store.get(key);
    this.store.delete(key);
    this.store.set(key, val);
    return val;
  }

  put(key, val) {
    if (this.store.has(key)) {
      this.store.delete(key);
    } else if (this.store.size >= this.limit) {
      const oldest = this.store.keys().next().value;
      this.store.delete(oldest);
    }
    this.store.set(key, val);
  }
}

console.log(new BoundedCache(4).get('missing'));
