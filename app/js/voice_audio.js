async function (used, duration, speed) {
  const candidates = this.filter((a) => {
    try {
      return a.nodeType === 1 && a.src.startsWith('blob:') && !used.includes(a.src) && Math.abs(a.duration - duration) < 0.01;
    } catch (e) {
      return false;
    }
  }).sort((a, b) => a.paused - b.paused);
  for (const audio of candidates) {
    let blob;
    try {
      blob = await (await fetch(audio.src)).blob();
    } catch (e) {
      continue;
    }
    if (!audio.paused) audio.playbackRate = speed;
    const bytes = new Uint8Array(await blob.arrayBuffer());
    let binary = '';
    for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return {src: audio.src, type: blob.type, data: btoa(binary)};
  }
  return null;
}
