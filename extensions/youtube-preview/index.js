// upterm built-in extension: YouTube Inline Preview (runs on JavaScriptCore FTL JIT / V8)

function parseTimestampSeconds(raw) {
  if (!raw) return 0;
  if (/^\d+$/.test(raw)) return parseInt(raw, 10);
  let total = 0;
  const h = raw.match(/(\d+)h/);
  const m = raw.match(/(\d+)m/);
  const s = raw.match(/(\d+)s/);
  if (h) total += parseInt(h[1], 10) * 3600;
  if (m) total += parseInt(m[1], 10) * 60;
  if (s) total += parseInt(s[1], 10);
  return total;
}

function extractYouTubeBlocks(text) {
  if (!text || typeof text !== 'string') return [];
  const pattern = /https?:\/\/(?:www\.|m\.)?(?:youtube\.com\/(?:watch\?[^\s"'<>]+|shorts\/([A-Za-z0-9_-]{11})|live\/([A-Za-z0-9_-]{11}))|youtu\.be\/([A-Za-z0-9_-]{11})(?:\?[^\s"'<>]*)?)/g;
  const seen = new Set();
  const blocks = [];
  let match;
  while ((match = pattern.exec(text)) !== null) {
    const fullUrl = match[0];
    let videoId = match[1] || match[2] || match[3] || '';
    let startSec = 0;
    if (!videoId) {
      const vMatch = fullUrl.match(/[?&]v=([A-Za-z0-9_-]{11})/);
      if (vMatch) videoId = vMatch[1];
    }
    const tMatch = fullUrl.match(/[?&](?:t|start)=([0-9hms]+)/);
    if (tMatch) startSec = parseTimestampSeconds(tMatch[1]);
    if (!videoId || seen.has(videoId)) continue;
    seen.add(videoId);
    const startParam = startSec > 0 ? `?start=${startSec}` : '';
    blocks.push({
      kind: 'youtube',
      title: `YouTube Video (${videoId})`,
      subtitle: startSec > 0 ? `Starts at ${startSec}s` : 'Inline expandable YouTube preview',
      url: fullUrl,
      videoId: videoId,
      startSec: startSec,
      embedUrl: `https://www.youtube-nocookie.com/embed/${videoId}${startParam}`,
      thumbnailUrl: `https://i.ytimg.com/vi/${videoId}/hqdefault.jpg`
    });
  }
  return blocks;
}

upterm.registerExtension('youtube-preview', {
  onOutput(payload) {
    return extractYouTubeBlocks(payload && payload.text);
  },
  onPaste(payload) {
    return extractYouTubeBlocks(payload && payload.text);
  }
});

upterm.registerCommand('youtube-preview', 'parse', 'Parse YouTube URL', (arg) => {
  return extractYouTubeBlocks(arg && arg.url ? arg.url : '');
});
