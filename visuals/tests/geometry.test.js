import test from 'node:test';
import assert from 'node:assert/strict';
import { nativeGeometry, navigationWheelGeometry } from '../src/geometry.js';

test('native MuJoCo cylinders keep local Z as their axle', () => {
  const geometry = nativeGeometry({type:'cylinder',size:[.03,.01,0]});
  geometry.computeBoundingBox();
  const {min,max} = geometry.boundingBox;
  assert.ok(Math.abs((max.z-min.z)-.02)<1e-7);
  assert.ok(Math.abs((max.y-min.y)-.06)<1e-7);
});

test('kinematic wheels spin around lateral Y without tipping', () => {
  const geometry = navigationWheelGeometry(.03);
  geometry.computeBoundingBox();
  const {min,max} = geometry.boundingBox;
  assert.ok(Math.abs((max.y-min.y)-.02)<1e-7);
  assert.ok(Math.abs((max.z-min.z)-.06)<1e-7);
});
