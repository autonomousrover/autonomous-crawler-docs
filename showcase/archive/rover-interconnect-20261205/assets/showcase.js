const launch=document.querySelector('[data-open-cad]');
launch?.addEventListener('click',()=>{
  const host=document.getElementById(launch.getAttribute('aria-controls'));
  if(!host.firstElementChild){
    const frame=document.createElement('iframe');
    frame.title='Interactive native enclosure CAD';
    frame.src=host.dataset.demoSrc;
    frame.loading='lazy';
    host.append(frame);
  }
  host.hidden=!host.hidden;
  launch.setAttribute('aria-expanded',String(!host.hidden));
  launch.textContent=host.hidden?'Load interactive CAD':'Close interactive CAD';
});
