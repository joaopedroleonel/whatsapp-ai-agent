const bubble = queryAll('message', query('chatOpen') || document).find((b) => b.dataset.id === ARGS.id);
const img = bubble && [...bubble.querySelectorAll('img')]
  .filter((i) => i.src.startsWith('blob:'))
  .sort((a, b) => b.naturalWidth * b.naturalHeight - a.naturalWidth * a.naturalHeight)[0];
if (!img) return null;
const blob = await (await fetch(img.src)).blob();
const bytes = new Uint8Array(await blob.arrayBuffer());
let binary = '';
for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
return {mime: blob.type || 'image/jpeg', data: btoa(binary), width: img.naturalWidth, height: img.naturalHeight};
