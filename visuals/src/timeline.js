export function bracketFrames(frames, time) {
  if (!frames.length) throw new Error('Empty recording');
  if (time <= frames[0].t) return { lo: 0, hi: 0, alpha: 0 };
  const last = frames.length - 1;
  if (time >= frames[last].t) return { lo: last, hi: last, alpha: 0 };
  let lo = 0, hi = last;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (frames[mid].t <= time) lo = mid;
    else hi = mid;
  }
  return { lo, hi, alpha: (time - frames[lo].t) / (frames[hi].t - frames[lo].t) };
}

export function advanceTime(time, elapsed, speed, duration) {
  const next = Math.min(duration, Math.max(0, time + elapsed * speed));
  return { time: next, ended: next >= duration };
}
