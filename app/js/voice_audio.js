async function (used, durations) {
  const audios = this.filter((a) => {
    try {
      return a.nodeType === 1 && a.src.startsWith('blob:') && !used.includes(a.src);
    } catch (e) {
      return false;
    }
  });
  const taken = new Set();
  const results = [];
  for (const duration of durations) {
    let found = null;
    for (const audio of audios.filter((a) => !taken.has(a.src) && Math.abs(a.duration - duration) < 0.01)) {
      try {
        const bytes = new Uint8Array(await (await fetch(audio.src)).arrayBuffer());
        let binary = '';
        for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
        taken.add(audio.src);
        found = {src: audio.src, data: btoa(binary)};
        break;
      } catch (e) {
        continue;
      }
    }
    results.push(found);
  }
  return results;
}
