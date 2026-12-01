import test from 'node:test';
import assert from 'node:assert/strict';
import { bracketFrames, advanceTime } from '../src/timeline.js';

const frames = [{ t: 0 }, { t: 0.002 }, { t: 0.022 }, { t: 4 }];
test('irregular native sampling interpolates by elapsed time', () => {
  const sample = bracketFrames(frames, 0.012);
  assert.equal(sample.lo, 1);
  assert.equal(sample.hi, 2);
  assert.ok(Math.abs(sample.alpha - 0.5) < 1e-10);
});
test('seeking stays inside the recorded endpoints', () => {
  assert.deepEqual(bracketFrames(frames, -1), { lo: 0, hi: 0, alpha: 0 });
  assert.deepEqual(bracketFrames(frames, 8), { lo: 3, hi: 3, alpha: 0 });
});
test('pause and replay speed have predictable clock behavior', () => {
  assert.deepEqual(advanceTime(2, 1, 0, 4), { time: 2, ended: false });
  assert.deepEqual(advanceTime(2, 0.5, 2, 4), { time: 3, ended: false });
  assert.deepEqual(advanceTime(3, 1, 2, 4), { time: 4, ended: true });
});
test('a one-frame recording is a valid static scene', () => {
  assert.deepEqual(bracketFrames([{t: 0}], 2), { lo: 0, hi: 0, alpha: 0 });
  assert.throws(() => bracketFrames([], 0), /empty/i);
});
