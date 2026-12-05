class PrefixTrie {
  constructor() {
    this.root = Object.create(null);
  }

  insertWord(word) {
    let cur = this.root;
    for (const ch of word) {
      if (!cur[ch]) cur[ch] = Object.create(null);
      cur = cur[ch];
    }
    cur.$end = true;
  }

  hasPrefix(prefix) {
    let cur = this.root;
    for (const ch of prefix) {
      if (!cur[ch]) return false;
      cur = cur[ch];
    }
    return true;
  }
}

const trie = new PrefixTrie();
trie.insertWord('code');
console.log(trie.hasPrefix('co'));
