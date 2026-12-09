/* Deployment-only aliases for byte-identical preserved assets. No network service. */
(function () {
  'use strict';
  const config = /*__PAGES_TRANSPORT_CONFIG__*/ null;
  if (!config) return;
  const root = new URL('../', document.currentScript.src);
  let aliases = config.aliases;
  if (!aliases) {
    aliases = Object.create(null);
    for (const [prefix, entries] of config.groups) {
      for (const [name, index] of entries) aliases[prefix + name] = config.targets[index];
    }
  }
  function mapped(value) {
    try {
      const url = new URL(String(value), document.baseURI);
      if (url.origin !== root.origin || !url.pathname.startsWith(root.pathname)) return null;
      const path = decodeURIComponent(url.pathname.slice(root.pathname.length));
      if (!Object.prototype.hasOwnProperty.call(aliases, path)) return null;
      const target = new URL(aliases[path], root);
      target.search = url.search;
      target.hash = url.hash;
      return target.href;
    } catch (_) { return null; }
  }
  const originalFetch = window.fetch;
  window.fetch = function (input, init) {
    const request = typeof Request !== 'undefined' && input instanceof Request;
    const method = String(init?.method || (request ? input.method : 'GET')).toUpperCase();
    const target = (method === 'GET' || method === 'HEAD') && mapped(request ? input.url : input);
    if (target) input = request ? new Request(target, input) : target;
    return originalFetch.call(this, input, init);
  };
  if (typeof XMLHttpRequest !== 'undefined') {
    const open = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function (method, url, ...rest) {
      const verb = String(method).toUpperCase();
      const target = (verb === 'GET' || verb === 'HEAD') && mapped(url);
      return open.call(this, method, target || url, ...rest);
    };
  }
  const originalSetAttribute = HTMLElement.prototype.setAttribute;
  const generatedDownloads = new WeakMap();
  function rememberDownload(element, original) {
    const path = new URL(String(original), document.baseURI).pathname;
    const name = decodeURIComponent(path.split('/').pop());
    const suffix = name.split('.').pop().toLowerCase();
    const binary = ['tif','gpkg','npz','step','stl','glb','gz','bin','pdf','csv','stp','zip','fzz','py','geojson','gpx','qgz'].includes(suffix);
    const current = element.getAttribute('download');
    if ((binary || current !== null) && (!current || current === generatedDownloads.get(element))) {
      originalSetAttribute.call(element, 'download', name);
      generatedDownloads.set(element, name);
    }
  }
  function propertyAlias(prototype, name, download) {
    const descriptor = Object.getOwnPropertyDescriptor(prototype, name);
    if (descriptor?.set) Object.defineProperty(prototype, name, {
      ...descriptor,
      set(value) {
        const target = mapped(value);
        if (target && download) rememberDownload(this, value);
        return descriptor.set.call(this, target || value);
      }
    });
  }
  if (typeof HTMLImageElement !== 'undefined') propertyAlias(HTMLImageElement.prototype, 'src', false);
  if (typeof HTMLAnchorElement !== 'undefined') propertyAlias(HTMLAnchorElement.prototype, 'href', true);
  HTMLElement.prototype.setAttribute = function (name, value) {
    const attribute = String(name).toLowerCase();
    const image = typeof HTMLImageElement !== 'undefined' && this instanceof HTMLImageElement && attribute === 'src';
    const anchor = typeof HTMLAnchorElement !== 'undefined' && this instanceof HTMLAnchorElement && attribute === 'href';
    if (image || anchor) {
      const target = mapped(value);
      if (target && anchor) rememberDownload(this, value);
      value = target || value;
    }
    return originalSetAttribute.call(this, name, value);
  };
}());
