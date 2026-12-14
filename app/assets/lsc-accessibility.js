/* Dependency-free LSC teaching accessibility preferences, v1.0.0. */
(() => {
  'use strict';
  const script = document.currentScript;
  const storageKey = script?.dataset.storageKey || 'lsc-teaching-a11y-v1';
  const defaults = {fontScale:100, letterSpacing:'normal', lineSpacing:'normal', highContrast:false, highlightLinks:false, reduceMotion:false};
  const allowed = {fontScale:[100,115,130,150,200], letterSpacing:['normal','wide','extra'], lineSpacing:['normal','relaxed']};
  let prefs = {...defaults};
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (saved && typeof saved === 'object' && !Array.isArray(saved)) {
      for (const key of Object.keys(defaults)) {
        if (allowed[key] ? allowed[key].includes(saved[key]) : typeof saved[key] === 'boolean') prefs[key] = saved[key];
      }
    }
  } catch (_) { /* Preferences still work in memory when storage is unavailable. */ }

  function start() {
    if (window.LSCAccessibility || !document.body.classList.contains('lsc-product')) return;
    const dialog = document.createElement('dialog');
    if (typeof dialog.showModal !== 'function') return;
    const es = document.documentElement.lang.toLowerCase().startsWith('es');
    const t = es ? {
      launcher:'Accesibilidad ADA', title:'Accesibilidad y apoyo ADA', close:'Cerrar panel de accesibilidad',
      hint:'Ajusta la lectura. Atajo: Alt + A.', size:'Tamaño del texto', spacing:'Separación de letras y palabras',
      line:'Interlineado', normal:'Normal', wide:'Amplia', extra:'Extra amplia', standard:'Estándar', relaxed:'Relajado',
      contrast:'Contraste alto', links:'Resaltar enlaces y foco', motion:'Reducir movimiento', reset:'Restablecer preferencias', on:'Sí', off:'No',
      statement:'Este recurso docente está diseñado para favorecer el acceso equitativo, con WCAG 2.2 nivel AA como objetivo de accesibilidad. Estos controles ajustan texto, espaciado, contraste, enlaces y movimiento. También puedes usar el zoom del navegador y tecnologías de asistencia.',
      support:'Si encuentras una barrera o necesitas un formato alternativo, avisa a tu docente e identifica la página o actividad afectada. Para solicitar adaptaciones formales conforme a la ADA o la Sección 504, contacta a ',
      end:'. Estas preferencias no sustituyen las adaptaciones académicas aprobadas.'
    } : {
      launcher:'ADA Accessibility', title:'Accessibility & ADA support', close:'Close accessibility panel',
      hint:'Customize reading comfort. Shortcut: Alt + A.', size:'Text size', spacing:'Letter & word separation',
      line:'Line spacing', normal:'Normal', wide:'Wide', extra:'Extra wide', standard:'Standard', relaxed:'Relaxed',
      contrast:'High contrast', links:'Highlight links & focus', motion:'Reduce motion', reset:'Reset preferences', on:'On', off:'Off',
      statement:'This teaching resource is designed to support equitable access, with WCAG 2.2 Level AA as its accessibility target. These controls adjust text, spacing, contrast, links and motion. You can also use browser zoom and assistive technology.',
      support:'If you encounter a barrier or need an alternative format, notify your instructor and identify the affected page or activity. For formal accommodations under the ADA or Section 504, contact ',
      end:'. These preferences do not replace approved academic accommodations.'
    };
    dialog.id = 'lsc-a11y-dialog';
    dialog.className = 'lsc-dialog';
    dialog.setAttribute('aria-labelledby','lsc-a11y-title');
    dialog.setAttribute('aria-describedby','lsc-a11y-hint');
    const group = (title,key,options) => `<fieldset><legend>${title}</legend><div class="lsc-options">${options.map(([value,label])=>`<button type="button" data-lsc-set="${key}" data-value="${value}" aria-pressed="false">${label}</button>`).join('')}</div></fieldset>`;
    const toggle = (key,label) => `<button type="button" role="switch" aria-checked="false" class="lsc-switch" data-lsc-toggle="${key}"><span>${label}</span><span aria-hidden="true" class="lsc-switch-state"></span></button>`;
    dialog.innerHTML = `<div class="lsc-dialog-head"><h2 id="lsc-a11y-title">${t.title}</h2><button type="button" class="lsc-dialog-close" aria-label="${t.close}" autofocus>×</button></div><p id="lsc-a11y-hint">${t.hint}</p>`
      + group(t.size,'fontScale',allowed.fontScale.map(v=>[v,`${v}%`]))
      + group(t.spacing,'letterSpacing',[['normal',t.normal],['wide',t.wide],['extra',t.extra]])
      + group(t.line,'lineSpacing',[['normal',t.standard],['relaxed',`${t.relaxed} (1.85×)`]])
      + `<div class="lsc-switches">${toggle('highContrast',t.contrast)}${toggle('highlightLinks',t.links)}${toggle('reduceMotion',t.motion)}</div>`
      + `<button type="button" class="lsc-button" data-lsc-reset>${t.reset}</button><section class="lsc-statement" aria-labelledby="lsc-panel-statement-title"><h3 id="lsc-panel-statement-title">${t.title}</h3><p>${t.statement}</p><p>${t.support}<a href="https://www.lonestar.edu/accessibility-services-resources.htm">Lone Star College Accessibility Services and Resources</a>${t.end}</p></section>`;
    const launcher = document.createElement('button');
    launcher.type = 'button'; launcher.className = 'lsc-a11y-launcher';
    launcher.setAttribute('aria-controls',dialog.id);
    launcher.setAttribute('aria-haspopup','dialog'); launcher.setAttribute('aria-expanded','false');
    launcher.setAttribute('aria-keyshortcuts','Alt+A');
    launcher.innerHTML = `<svg class="lsc-a11y-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><circle cx="12" cy="4" r="2"/><path d="M3 8h18M12 6v7m0 0-5 9m5-9 5 9"/></svg><span>${t.launcher}</span>`;
    document.body.append(dialog,launcher);
    for (const b of document.querySelectorAll('[data-lsc-a11y-open]')) {
      b.hidden = false;
      b.setAttribute('aria-expanded','false');
    }
    const osMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let previousFocus;
    function effectiveMotion() { return prefs.reduceMotion || osMotion.matches; }
    function announceChange() {
      document.dispatchEvent(new CustomEvent('lsc-accessibility-change',{detail:{preferences:{...prefs},reduceMotion:effectiveMotion()}}));
    }
    function apply(save = true) {
      const root = document.documentElement;
      root.classList.add('lsc-a11y-enabled');
      root.style.setProperty('--lsc-text-scale',String(prefs.fontScale / 100));
      root.style.setProperty('--lsc-letter-spacing',{normal:'normal',wide:'0.05em',extra:'0.12em'}[prefs.letterSpacing]);
      root.style.setProperty('--lsc-word-spacing',{normal:'normal',wide:'0.12em',extra:'0.16em'}[prefs.letterSpacing]);
      root.style.setProperty('--lsc-line-height',prefs.lineSpacing === 'relaxed' ? '1.85' : '1.6');
      root.classList.toggle('lsc-high-contrast',prefs.highContrast);
      root.classList.toggle('lsc-highlight-links',prefs.highlightLinks);
      root.classList.toggle('lsc-reduce-motion',effectiveMotion());
      for (const button of dialog.querySelectorAll('[data-lsc-set]')) button.setAttribute('aria-pressed',String(prefs[button.dataset.lscSet]) === button.dataset.value ? 'true':'false');
      for (const button of dialog.querySelectorAll('[data-lsc-toggle]')) {
        const on = prefs[button.dataset.lscToggle];
        button.setAttribute('aria-checked',String(on)); button.querySelector('.lsc-switch-state').textContent = on ? t.on : t.off;
      }
      if (save) { try { localStorage.setItem(storageKey,JSON.stringify(prefs)); } catch (_) {} }
      announceChange();
    }
    function setExpanded(value) {
      launcher.setAttribute('aria-expanded',String(value));
      for (const b of document.querySelectorAll('[data-lsc-a11y-open]')) b.setAttribute('aria-expanded',String(value));
    }
    function open() {
      if (dialog.open) return;
      previousFocus = document.activeElement; dialog.showModal(); setExpanded(true);
    }
    function close() { if (dialog.open) dialog.close(); }
    launcher.addEventListener('click',open);
    dialog.querySelector('.lsc-dialog-close').addEventListener('click',close);
    dialog.addEventListener('close',() => {
      setExpanded(false);
      if (previousFocus?.isConnected && typeof previousFocus.focus === 'function') previousFocus.focus();
    });
    dialog.addEventListener('click',event => {
      const button = event.target.closest('button');
      if (button?.dataset.lscSet) {
        const key = button.dataset.lscSet;
        const value = key === 'fontScale' ? Number(button.dataset.value) : button.dataset.value;
        if (allowed[key]?.includes(value)) { prefs[key] = value; apply(); }
      } else if (button?.dataset.lscToggle) {
        const key = button.dataset.lscToggle;
        if (typeof defaults[key] === 'boolean') { prefs[key] = !prefs[key]; apply(); }
      } else if (button?.hasAttribute('data-lsc-reset')) { prefs = {...defaults}; apply(); }
      if (event.target === dialog) {
        const r = dialog.getBoundingClientRect();
        if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) close();
      }
    });
    document.addEventListener('click',event => {
      if (event.target.closest('[data-lsc-a11y-open]')) open();
    });
    document.addEventListener('keydown',event => {
      if (event.target.closest('input:not([type=radio]),textarea,select,[contenteditable="true"]')) return;
      if (event.altKey && !event.ctrlKey && !event.metaKey && (event.code === 'KeyA' || event.key.toLowerCase() === 'a')) {
        event.preventDefault(); dialog.open ? close() : open();
      }
    });
    osMotion.addEventListener?.('change',() => apply(false));
    window.LSCAccessibility = {open,close,getPreferences:()=>({...prefs}),prefersReducedMotion:effectiveMotion};
    apply(false);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',start,{once:true}); else start();
})();
