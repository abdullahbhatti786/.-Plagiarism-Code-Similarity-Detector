function runTaskQueue(tasks, maxWorkers) {
  const active = [];
  const finished = [];
  let cursor = 0;

  while (cursor < tasks.length || active.length > 0) {
    while (active.length < maxWorkers && cursor < tasks.length) {
      const job = tasks[cursor++];
      active.push({ id: job.id, remaining: job.duration });
    }
    active.sort((a, b) => a.remaining - b.remaining);
    const done = active.shift();
    if (done) {
      finished.push(done.id);
    }
  }
  return finished;
}

console.log(JSON.stringify(runTaskQueue([{ id: 'A', duration: 3 }], 2)));
