// Portfolio Izri Meziane — scripts communs
(function () {
  // Liens « Infrastructure » dans le sous-menu Projets, s'ils manquent sur la page
  document.querySelectorAll('.submenu').forEach((ul) => {
    if (!ul.querySelector('a[href="projets-e5.html"]')) return;
    [['infrastructure-3d.html', 'Infrastructure en 3D', 'Vue 3D interactive'],
     ['infrastructure.html', "Schéma de l'infrastructure", 'Infra MMT interactive']].forEach(([href, t, sub]) => {
      if (ul.querySelector(`a[href="${href}"]`)) return;
      const li = document.createElement('li');
      li.innerHTML = `<a href="${href}"><strong>${t}</strong><span>${sub}</span></a>`;
      ul.insertBefore(li, ul.firstChild);
    });
  });

  // Menu mobile
  const burger = document.querySelector('.burger');
  const menu = document.querySelector('.menu');
  if (burger && menu) {
    burger.addEventListener('click', () => {
      const open = menu.classList.toggle('open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      burger.textContent = open ? '✕ Fermer' : '☰ Menu';
    });
  }

  // Apparition au défilement + remplissage des barres de compétences
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add('visible');
      e.target.querySelectorAll('.bar > i[data-w]').forEach((b) => { b.style.width = b.dataset.w + '%'; });
      io.unobserve(e.target);
    });
  }, { threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach((el) => io.observe(el));

  // Filtres (page procédures) : boutons [data-filter], cartes [data-cat]
  document.querySelectorAll('[data-filters]').forEach((group) => {
    const target = document.querySelector(group.dataset.filters);
    group.querySelectorAll('.filter').forEach((btn) => {
      btn.addEventListener('click', () => {
        group.querySelectorAll('.filter').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        const f = btn.dataset.filter;
        target.querySelectorAll('[data-cat]').forEach((card) => {
          const cats = card.dataset.cat.split(' ');
          card.classList.toggle('hidden', !(f === 'all' || cats.includes(f)));
        });
      });
    });
  });

  // Onglets (page BTS SIO) : boutons [data-tab], panneaux #id
  document.querySelectorAll('[data-tabs]').forEach((group) => {
    group.querySelectorAll('.filter').forEach((btn) => {
      btn.addEventListener('click', () => {
        group.querySelectorAll('.filter').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        document.querySelectorAll(group.dataset.tabs).forEach((p) => p.classList.remove('active'));
        const panel = document.getElementById(btn.dataset.tab);
        if (panel) panel.classList.add('active');
      });
    });
  });

  // Terminal animé (accueil)
  const term = document.querySelector('[data-terminal]');
  if (term) {
    const lines = [
      ['cmd', 'whoami'],
      ['out', 'izri.meziane — étudiant BTS SIO SISR'],
      ['cmd', 'cat competences.txt'],
      ['out', 'pfSense · VLAN · Active Directory · Proxmox'],
      ['out', 'Zabbix · GLPI · Exchange · GPO'],
      ['cmd', 'echo $STATUS'],
      ['out', 'Alternant chez Orange — dès août 2026'],
    ];
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    term.innerHTML = '';
    let i = 0;
    const render = (line) => {
      const div = document.createElement('div');
      if (line[0] === 'cmd') div.innerHTML = '<span class="p">izri@sio</span>:<span class="k">~</span>$ ' + line[1];
      else div.textContent = line[1];
      term.appendChild(div);
    };
    const next = () => {
      if (i >= lines.length) {
        const c = document.createElement('div');
        c.innerHTML = '<span class="p">izri@sio</span>:<span class="k">~</span>$ <span class="cursor"></span>';
        term.appendChild(c);
        return;
      }
      render(lines[i++]);
      setTimeout(next, reduce ? 0 : (lines[i - 1][0] === 'cmd' ? 450 : 250));
    };
    next();
  }

  // Formulaire de contact : ouvre la messagerie avec le message pré-rempli
  const form = document.querySelector('[data-mailto]');
  if (form) {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const d = new FormData(form);
      const subject = encodeURIComponent('Portfolio — message de ' + (d.get('nom') || ''));
      const body = encodeURIComponent((d.get('message') || '') + '\n\n— ' + (d.get('nom') || '') + ' (' + (d.get('email') || '') + ')');
      window.location.href = 'mailto:' + form.dataset.mailto + '?subject=' + subject + '&body=' + body;
    });
  }
})();
