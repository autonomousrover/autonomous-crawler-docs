import * as THREE from 'three';

export function nativeGeometry(description) {
  const s = description.size;
  if (description.type === 'box') return new THREE.BoxGeometry(s[0]*2,s[1]*2,s[2]*2);
  if (description.type === 'cylinder') return new THREE.CylinderGeometry(s[0],s[0],s[1]*2,32).rotateX(Math.PI/2);
  if (description.type === 'plane') return new THREE.PlaneGeometry(100,100);
  throw new Error(`Unsupported native geometry: ${description.type}`);
}

export function navigationWheelGeometry(radius) {
  return new THREE.CylinderGeometry(radius,radius,.02,28);
}
