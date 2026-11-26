(() => {
  const form = document.querySelector('#filters');
  const grid = document.querySelector('#book-grid');
  const status = document.querySelector('#status');
  const count = document.querySelector('#result-count');
  const pageLabel = document.querySelector('#page-label');
  const prev = document.querySelector('#prev');
  const next = document.querySelector('#next');
  const search = document.querySelector('#search');
  const category = document.querySelector('#category');
  const yearMin = document.querySelector('#year-min');
  const available = document.querySelector('#available');
  const ordering = document.querySelector('#ordering');
  let page = 1;
  let totalPages = 1;
  let debounce;
  const label = value => ({ingenieria:'Ingeniería',ciencias:'Ciencias',humanidades:'Humanidades',economia:'Economía',investigacion:'Investigación'}[value] || value || 'General');

  function card(book) {
    const article = document.createElement('article');
    article.className = 'book-card';
    const cover = document.createElement('div');
    cover.className = `book-cover ${book.categoria || ''}`;
    cover.setAttribute('aria-hidden', 'true');
    const line = document.createElement('span'); line.className = 'cover-line';
    const title = document.createElement('span'); title.className = 'cover-title'; title.textContent = book.titulo;
    const mark = document.createElement('span'); mark.className = 'cover-mark'; mark.textContent = 'U';
    cover.append(line, title, mark);
    const info = document.createElement('div'); info.className = 'book-info';
    const area = document.createElement('div'); area.className = 'book-category'; area.textContent = label(book.categoria);
    const heading = document.createElement('h3'); heading.className = 'book-title'; heading.textContent = book.titulo;
    const author = document.createElement('p'); author.className = 'book-author'; author.textContent = book.autor?.nombre || 'Autor no especificado';
    const details = document.createElement('div'); details.className = 'book-details';
    const year = document.createElement('span'); year.textContent = book.anio;
    const availabilityTag = document.createElement('span');
    const inStock = book.stock > 0;
    availabilityTag.className = `availability-tag${inStock ? '' : ' out'}`;
    availabilityTag.textContent = inStock ? `${book.stock} disponibles` : 'No disponible';
    details.append(year, availabilityTag); info.append(area, heading, author, details); article.append(cover, info);
    return article;
  }

  async function load() {
    status.textContent = 'Buscando en la colección…'; status.className = 'status';
    grid.replaceChildren();
    const params = new URLSearchParams({page, ordering: ordering.value});
    if (search.value.trim()) params.set('search', search.value.trim());
    if (category.value) params.set('categoria', category.value);
    if (yearMin.value) params.set('anio__gte', yearMin.value);
    if (available.checked) params.set('disponible', 'true');
    try {
      const response = await fetch(`/api/libros/?${params.toString()}`, {headers: {'Accept':'application/json'}});
      if (!response.ok) throw new Error(`La API respondió ${response.status}.`);
      const data = await response.json();
      totalPages = Math.max(1, Math.ceil(data.count / 20));
      count.textContent = `${data.count} ${data.count === 1 ? 'libro encontrado' : 'libros encontrados'}`;
      pageLabel.textContent = `Página ${page} de ${totalPages}`;
      prev.disabled = !data.previous; next.disabled = !data.next;
      if (data.results.length) grid.append(...data.results.map(card));
      else {
        const empty = document.createElement('div'); empty.className = 'empty-state';
        const title = document.createElement('strong'); title.textContent = 'No encontramos resultados';
        const hint = document.createElement('span'); hint.textContent = 'Prueba con otra búsqueda o limpia alguno de los filtros.';
        empty.append(title, hint); grid.append(empty);
      }
      status.textContent = '';
    } catch (error) {
      count.textContent = 'Colección no disponible';
      status.textContent = `${error.message} Comprueba que el servidor esté en ejecución.`;
      status.className = 'status error';
    }
  }

  function filtersChanged() { page = 1; load(); }
  search.addEventListener('input', () => { clearTimeout(debounce); debounce = setTimeout(filtersChanged, 280); });
  [category, yearMin, available, ordering].forEach(control => control.addEventListener('change', filtersChanged));
  form.addEventListener('submit', event => { event.preventDefault(); filtersChanged(); });
  form.addEventListener('reset', () => { setTimeout(() => { page = 1; document.querySelectorAll('.chip').forEach(chip => chip.classList.toggle('selected', chip.dataset.category === '')); load(); }, 0); });
  document.querySelector('#chips').addEventListener('click', event => {
    const chip = event.target.closest('[data-category]'); if (!chip) return;
    category.value = chip.dataset.category;
    document.querySelectorAll('.chip').forEach(item => item.classList.toggle('selected', item === chip));
    filtersChanged();
  });
  prev.addEventListener('click', () => { if (page > 1) { page--; load(); } });
  next.addEventListener('click', () => { if (page < totalPages) { page++; load(); } });
  load();
})();
