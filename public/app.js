const LABELS = { easy: 'Лёгкая', medium: 'Средняя', hard: 'Сложная' };

const grid = document.getElementById('recipes-grid');
const statCount = document.getElementById('stat-count');
const statTime = document.getElementById('stat-time');
const errorBox = document.getElementById('error-box');

const filterForm = document.getElementById('filter-form');
const filterDiff = document.getElementById('filter-difficulty');
const filterTime = document.getElementById('filter-max-time');

const recipeModal = document.getElementById('recipe-modal');
const recipeForm = document.getElementById('recipe-form');
const recipeError = document.getElementById('recipe-error');

const ingModal = document.getElementById('ing-modal');
const ingForm = document.getElementById('ing-form');
const ingError = document.getElementById('ing-error');

const el = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
};

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Ошибка ${res.status}`);
  return data;
}

async function loadRecipes() {
  errorBox.classList.add('hidden');
  const params = new URLSearchParams();
  if (filterDiff.value) params.set('difficulty', filterDiff.value);
  if (filterTime.value.trim()) params.set('max_time', filterTime.value.trim());

  try {
    const q = params.toString();
    const data = await api('/api/recipes' + (q ? `?${q}` : ''));
    statCount.textContent = data.count;
    statTime.textContent = data.total_cooking_time;
    render(data.recipes);
  } catch (e) {
    errorBox.textContent = e.message;
    errorBox.classList.remove('hidden');
  }
}

function render(recipes) {
  grid.replaceChildren();
  if (!recipes.length) {
    grid.appendChild(el('p', 'muted', 'Рецептов пока нет.'));
    return;
  }

  for (const r of recipes) {
    const card = el('article', 'card');

    const head = el('div', 'card-head');
    head.append(el('h3', '', r.name), el('span', `badge ${r.difficulty}`, LABELS[r.difficulty]));
    card.append(head, el('p', 'muted', `Время: ${r.cooking_time} мин`));

    card.appendChild(el('strong', '', 'Ингредиенты:'));
    if (r.ingredients.length) {
      const ul = el('ul');
      for (const i of r.ingredients) {
        const li = el('li', '', `${i.name} — ${i.quantity} ${i.unit}`);
        const del = el('button', 'del-ing', '×');
        del.type = 'button';
        del.onclick = async () => {
          await api(`/api/ingredients/${i.id}`, { method: 'DELETE' });
          loadRecipes();
        };
        li.appendChild(del);
        ul.appendChild(li);
      }
      card.appendChild(ul);
    } else {
      card.appendChild(el('p', 'muted', 'Нет ингредиентов'));
    }

    const steps = (r.steps || '').split('\n').map(s => s.trim()).filter(Boolean);
    if (steps.length) {
      card.appendChild(el('strong', '', 'Шаги:'));
      const ol = el('ol');
      steps.forEach(s => ol.appendChild(el('li', '', s)));
      card.appendChild(ol);
    }

    const actions = el('div', 'row');
    const bIng = el('button', 'btn', '+ Ингредиент');
    const bEdit = el('button', 'btn', 'Изменить');
    const bDel = el('button', 'btn danger', 'Удалить');

    bIng.onclick = () => {
      ingError.classList.add('hidden');
      ingForm.reset();
      document.getElementById('ing-recipe-id').value = r.id;
      ingModal.showModal();
    };
    bEdit.onclick = () => openRecipeModal(r);
    bDel.onclick = async () => {
      await api(`/api/recipes/${r.id}`, { method: 'DELETE' });
      loadRecipes();
    };

    actions.append(bIng, bEdit, bDel);
    card.appendChild(actions);
    grid.appendChild(card);
  }
}

function openRecipeModal(r = null) {
  recipeError.classList.add('hidden');
  recipeForm.reset();
  document.getElementById('recipe-modal-title').textContent = r ? 'Редактировать рецепт' : 'Новый рецепт';
  document.getElementById('recipe-id').value = r ? r.id : '';
  if (r) {
    document.getElementById('recipe-name').value = r.name;
    document.getElementById('recipe-difficulty').value = r.difficulty;
    document.getElementById('recipe-time').value = r.cooking_time;
    document.getElementById('recipe-steps').value = r.steps || '';
  }
  recipeModal.showModal();
}

document.getElementById('add-recipe-btn').onclick = () => openRecipeModal();
document.querySelectorAll('[data-close]').forEach(b => {
  b.onclick = () => document.getElementById(b.dataset.close).close();
});

filterForm.onsubmit = e => {
  e.preventDefault();
  loadRecipes();
};

document.getElementById('reset-btn').onclick = () => {
  filterForm.reset();
  loadRecipes();
};

recipeForm.onsubmit = async e => {
  e.preventDefault();
  recipeError.classList.add('hidden');
  const id = document.getElementById('recipe-id').value;
  const body = JSON.stringify({
    name: document.getElementById('recipe-name').value.trim(),
    difficulty: document.getElementById('recipe-difficulty').value,
    cooking_time: Number(document.getElementById('recipe-time').value),
    steps: document.getElementById('recipe-steps').value.trim(),
  });
  try {
    await api(id ? `/api/recipes/${id}` : '/api/recipes', {
      method: id ? 'PUT' : 'POST',
      body,
    });
    recipeModal.close();
    loadRecipes();
  } catch (err) {
    recipeError.textContent = err.message;
    recipeError.classList.remove('hidden');
  }
};

ingForm.onsubmit = async e => {
  e.preventDefault();
  ingError.classList.add('hidden');
  const id = document.getElementById('ing-recipe-id').value;
  const body = JSON.stringify({
    name: document.getElementById('ing-name').value.trim(),
    quantity: Number(document.getElementById('ing-qty').value),
    unit: document.getElementById('ing-unit').value.trim(),
  });
  try {
    await api(`/api/recipes/${id}/ingredients`, { method: 'POST', body });
    ingModal.close();
    loadRecipes();
  } catch (err) {
    ingError.textContent = err.message;
    ingError.classList.remove('hidden');
  }
};

loadRecipes();
