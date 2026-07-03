const API = 'http://127.0.0.1:5000';

/* ── UTILISATEUR CONNECTÉ ── */
const user   = JSON.parse(localStorage.getItem('studyflow_user') || 'null');
const userId = user?.id ?? null;

/* ── ÉLÉMENTS DU FORMULAIRE D'AJOUT ──
   On récupère chaque champ du formulaire pour lire et réinitialiser les valeurs */
const titleInput    = document.getElementById('title');
const subjectInput  = document.getElementById('subject');
const priorityInput = document.getElementById('priority');
const deadlineInput = document.getElementById('deadline');
const addBtn        = document.getElementById('add-btn');
const taskListEl    = document.getElementById('task-list');

/* ── INDICATEURS DE STATISTIQUES (tuiles en haut de page) ── */
const totalEl     = document.getElementById('total-tasks');
const doneEl      = document.getElementById('done-tasks');
const xpEl        = document.getElementById('xp-count');
const levelEl     = document.getElementById('level-value');
const xpBarFill   = document.getElementById('xp-bar-fill');
const xpToNextEl  = document.getElementById('xp-to-next');
const stressEl    = document.getElementById('stress-level');
const fillEl      = document.getElementById('progress-fill');
const textEl      = document.getElementById('progress-text');
const subFilter   = document.getElementById('filter-subject');
const statFilter  = document.getElementById('filter-status');

/* ── ÉLÉMENTS DE LA FENÊTRE DE MODIFICATION ──
   La modale est la fenêtre qui s'ouvre quand on clique sur "Modifier" */
const modalOverlay  = document.getElementById('modal-overlay');
const modalClose    = document.getElementById('modal-close');
const modalCancel   = document.getElementById('modal-cancel');
const modalSave     = document.getElementById('modal-save');
const editTitleEl   = document.getElementById('edit-title');
const editSubjectEl = document.getElementById('edit-subject');
const editPrioEl    = document.getElementById('edit-priority');
const editDlEl      = document.getElementById('edit-deadline');

let tasks       = [];         // Liste de toutes les tâches chargées depuis le serveur
let currentSort = 'default'; // Critère de tri actif : 'default', 'deadline' ou 'priority'
let editingId   = null;      // Identifiant de la tâche en cours de modification

/* ══════════════════════════════════════
   APPELS API — Fonctions qui communiquent avec le serveur
══════════════════════════════════════ */

async function fetchTasks() {
  try {
    const r = await fetch(`${API}/tasks?user_id=${userId}`);
    tasks = await r.json();
    updateKPIs();
    updateSubjectFilter();
    renderTasks();
  } catch (e) {
    console.error('Erreur chargement :', e);
  }
}

async function addTask() {
  const title    = titleInput.value.trim();
  const subject  = subjectInput.value.trim() || 'Général';
  const priority = priorityInput.value;
  const deadline = deadlineInput.value;

  if (!title) { shake(titleInput); return; }

  addBtn.disabled = true;
  try {
    await fetch(`${API}/tasks`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, subject, priority, deadline, user_id: userId })
    });
    titleInput.value    = '';
    subjectInput.value  = '';
    priorityInput.value = 'Faible';
    deadlineInput.value = '';
    await fetchTasks();
  } catch (e) {
    console.error('Erreur ajout :', e);
  } finally {
    addBtn.disabled = false;
  }
}

async function markAsDone(id) {
  try {
    await fetch(`${API}/tasks/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: 'Terminée', user_id: userId })
    });
    await fetchTasks();
  } catch (e) {
    console.error('Erreur mise à jour :', e);
  }
}

async function deleteTask(id) {
  try {
    await fetch(`${API}/tasks/${id}?user_id=${userId}`, { method: 'DELETE' });
    await fetchTasks();
  } catch (e) {
    console.error('Erreur suppression :', e);
  }
}

async function saveEdit() {
  const title    = editTitleEl.value.trim();
  const subject  = editSubjectEl.value.trim() || 'Général';
  const priority = editPrioEl.value;
  const deadline = editDlEl.value;

  if (!title) { shake(editTitleEl); return; }

  modalSave.disabled = true;
  try {
    await fetch(`${API}/tasks/${editingId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, subject, priority, deadline, user_id: userId })
    });
    closeModal();
    await fetchTasks();
  } catch (e) {
    console.error('Erreur édition :', e);
  } finally {
    modalSave.disabled = false;
  }
}

/* ══════════════════════════════════════
   KPIS & NIVEAU
══════════════════════════════════════ */

function updateKPIs() {
  const total = tasks.length;
  const done  = tasks.filter(t => t.status === 'Terminée').length;
  const xp    = tasks.filter(t => t.status === 'Terminée')
                     .reduce((s, t) => s + (t.priority === 'Haute' ? 30 : t.priority === 'Moyenne' ? 20 : 10), 0);

  totalEl.textContent = total;
  doneEl.textContent  = done;

  /* Niveau XP */
  const level     = Math.floor(xp / 100) + 1;
  const xpInLevel = xp % 100;
  const toNext    = 100 - xpInLevel;

  xpEl.textContent        = xp;
  levelEl.textContent     = level;
  xpBarFill.style.width   = xpInLevel + '%';
  xpToNextEl.textContent  = toNext;

  /* Progression globale */
  const pct = total > 0 ? Math.round((done / total) * 100) : 0;
  fillEl.style.width = pct + '%';
  textEl.textContent = pct + ' %';

  updateStress();
}

function updateStress() {
  const today = new Date(); today.setHours(0, 0, 0, 0);
  let level = 'Faible', color = '#10b981';

  for (const t of tasks) {
    if (t.status === 'Terminée' || !t.deadline) continue;
    const dl   = new Date(t.deadline); dl.setHours(0, 0, 0, 0);
    const days = Math.ceil((dl - today) / 86400000);
    if (days >= 0 && days <= 7) {
      if (t.priority === 'Haute')                         { level = 'Élevé'; color = '#ef4444'; break; }
      if (t.priority === 'Moyenne' && level !== 'Élevé') { level = 'Moyen'; color = '#f59e0b'; }
    }
  }
  stressEl.textContent = level;
  stressEl.style.color = color;
}

/* ══════════════════════════════════════
   FILTRES & TRI
══════════════════════════════════════ */

function updateSubjectFilter() {
  const cur  = subFilter.value;
  const subs = [...new Set(tasks.map(t => t.subject).filter(Boolean))];
  subFilter.innerHTML = '<option value="all">Toutes les matières</option>';
  subs.forEach(s => {
    const o = document.createElement('option');
    o.value = s; o.textContent = s;
    subFilter.appendChild(o);
  });
  if (subs.includes(cur)) subFilter.value = cur;
}

const PRIO_WEIGHT = { 'Haute': 3, 'Moyenne': 2, 'Faible': 1 };

function getSortedTasks(list) {
  if (currentSort === 'deadline') {
    return [...list].sort((a, b) => {
      if (!a.deadline && !b.deadline) return 0;
      if (!a.deadline) return 1;
      if (!b.deadline) return -1;
      return new Date(a.deadline) - new Date(b.deadline);
    });
  }
  if (currentSort === 'priority') {
    return [...list].sort((a, b) => (PRIO_WEIGHT[b.priority] || 0) - (PRIO_WEIGHT[a.priority] || 0));
  }
  return list; // ordre par défaut = ordre de l'API (plus récent en premier)
}

/* ══════════════════════════════════════
   RENDER
══════════════════════════════════════ */

function renderTasks() {
  const subVal  = subFilter.value;
  const statVal = statFilter.value;
  const today   = new Date(); today.setHours(0, 0, 0, 0);

  const filtered = tasks.filter(t =>
    (subVal  === 'all' || t.subject === subVal) &&
    (statVal === 'all' || t.status  === statVal)
  );

  const list = getSortedTasks(filtered);

  taskListEl.innerHTML = '';

  if (!list.length) {
    taskListEl.innerHTML = '<p>Aucune tâche trouvée.</p>';
    return;
  }

  list.forEach(t => {
    const cls      = t.priority === 'Haute' ? 'high' : t.priority === 'Moyenne' ? 'medium' : 'low';
    const done     = t.status === 'Terminée';
    const overdue  = !done && t.deadline && new Date(t.deadline) < today;

    const div = document.createElement('div');
    div.className = `task-item ${cls}`;
    div.innerHTML = `
      <div class="task-header">
        <div class="task-title">${t.title}</div>
        <div class="task-meta">
          <span class="badge badge-priority">${t.priority}</span>
          <span class="badge badge-status">${t.status}</span>
          ${overdue ? '<span class="badge badge-overdue">⚠ En retard</span>' : ''}
        </div>
      </div>
      <div class="task-meta">
        <p><strong>Matière :</strong> ${t.subject || 'Général'}</p>
        <p><strong>Deadline :</strong> ${t.deadline || 'Non définie'}</p>
      </div>
      <div class="task-actions">
        <button class="edit-btn"   onclick="openEdit(${t.id})">✎ Modifier</button>
        ${!done ? `<button class="done-btn" onclick="markAsDone(${t.id})">✓ Terminer</button>` : ''}
        <button class="delete-btn" onclick="deleteTask(${t.id})">✕ Supprimer</button>
      </div>`;
    taskListEl.appendChild(div);
  });
}

/* ══════════════════════════════════════
   MODAL ÉDITION
══════════════════════════════════════ */

function openEdit(id) {
  const t = tasks.find(t => t.id === id);
  if (!t) return;

  editingId           = id;
  editTitleEl.value   = t.title;
  editSubjectEl.value = t.subject || '';
  editPrioEl.value    = t.priority;
  editDlEl.value      = t.deadline || '';

  modalOverlay.classList.add('open');
  editTitleEl.focus();
}

function closeModal() {
  modalOverlay.classList.remove('open');
  editingId = null;
}

modalClose.addEventListener('click', closeModal);
modalCancel.addEventListener('click', closeModal);
modalSave.addEventListener('click', saveEdit);

/* Fermer en cliquant sur l'overlay */
modalOverlay.addEventListener('click', e => {
  if (e.target === modalOverlay) closeModal();
});

/* Fermer avec Escape */
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && modalOverlay.classList.contains('open')) closeModal();
});

/* ══════════════════════════════════════
   TRI — BOUTONS
══════════════════════════════════════ */

document.querySelectorAll('.sort-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.sort-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentSort = btn.dataset.sort;
    renderTasks();
  });
});

/* ══════════════════════════════════════
   UTILITAIRES
══════════════════════════════════════ */

function shake(el) {
  el.style.animation = 'none';
  el.offsetHeight;
  el.style.animation = 'shake .35s ease';
  el.addEventListener('animationend', () => el.style.animation = '', { once: true });
}

/* ══════════════════════════════════════
   NAVBAR
══════════════════════════════════════ */

if (user) {
  const el = document.getElementById('welcome-msg');
  if (el) el.textContent = `Bonjour, ${user.name} 👋`;
}

document.getElementById('logout-btn')?.addEventListener('click', () => {
  localStorage.removeItem('studyflow_user');
  window.location.href = 'landing.html';
});

/* ══════════════════════════════════════
   ÉVÉNEMENTS & INITIALISATION
══════════════════════════════════════ */

addBtn.addEventListener('click', addTask);
subFilter.addEventListener('change', renderTasks);
statFilter.addEventListener('change', renderTasks);

/* Exposer les fonctions appelées en inline onclick */
window.markAsDone = markAsDone;
window.deleteTask  = deleteTask;
window.openEdit    = openEdit;

fetchTasks();
